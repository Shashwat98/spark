"""A goal's numbers (P3-03, D-094, D-098c, D-101): fit, planned and done hours, and the
weekly status line. Computed here from SQL, never by a model; the model only narrates them.

The device computes the same numbers from Dexie (`frontend/src/lib/goalStats.ts`) so the
plan screen works offline. Both are checked against `frontend/src/lib/goalStats.cases.json`
(written by `scripts/goal_stats_cases.py`), so they can't drift. Change the logic here
first, then in the TypeScript, in the same order of operations: the two must round alike.

**A plan's hours a week** (the fit, SCREENS §10.3's "Every week"): the minutes of its
current targets that repeat, recurring actions and `at_least` metric targets. One-off
actions and `at_most` metric targets (a limit, not time given) aren't in it.

**A week** (Monday to Sunday, in the laptop's time zone; D-089) counts the goal's days
from `starts_on`, up to and including the day it was paused or finished. For each of the
current version's targets:
- a recurring action: its task's occurrences on those days, each its own minutes; done when
  a `task_done` event names the occurrence. One that was moved counts on the day it's on
  now ("3 of 4" here, "of 6" there); a skipped one stays in its own week's number (D-114);
- a one-off action: its whole minutes in the week of its task's `due_date` (else the
  target's, else the day the plan started); done when its task is done;
- an `at_least` metric target: its minutes a week, prorated by the days counted. A day's
  value is its latest log (as on Today). Done is the logged duration capped at the target
  (D-098c), or for a number metric the share of the target reached; never more than planned.
"Things" (the "3 of 5 this week") are occurrences, one-offs, and a metric target's days
(`per: day`) or its week (`per: week`).

**Items** (P3-09, Weekly adjust's "Planned and done"): the same numbers per target that
counts in the week, in the targets' order; the totals are their sums.
"""

import math
import uuid
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Any

from dateutil.tz import tzlocal
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CalendarEvent, Event, Metric, Node, Task
from app.schemas.settings import FreeWindow
from app.services import settings
from app.services.errors import NotFound
from app.services.tasks import occurrence_of, occurrences_on

Meta = dict[str, Any]


def round_half_up(x: float) -> int:
    return math.floor(x + 0.5)


def week_start_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _local_midnight(day: date, tz: tzinfo) -> datetime:
    return datetime.combine(day, time(0), tzinfo=tz).astimezone(UTC)


def _local_day(moment: datetime | str, tz: tzinfo) -> date:
    if isinstance(moment, str):
        moment = datetime.fromisoformat(moment)
    return moment.astimezone(tz).date()


# ---------------------------------------------------------------- pure parts


def plan_minutes(targets: list[Meta]) -> int:
    """A plan's hours a week, in minutes, from its current targets' metadata."""
    total = 0
    for meta in targets:
        if meta["kind"] == "action":
            total += meta["est_minutes"]
        elif meta["kind"] == "metric" and meta["target"].get("direction", "at_least") == "at_least":
            total += meta["est_minutes"]
    return total


def counted_days(goal: Meta, week_start: date, tz: tzinfo) -> list[date]:
    """The week's days the goal was running: from its start, through a pause or finish."""
    starts_on = goal.get("starts_on")
    if starts_on is None:
        return []
    first = date.fromisoformat(starts_on)
    ends = [_local_day(goal[k], tz) for k in ("paused_at", "finished_at") if goal.get(k)]
    last = min(ends) if ends else None
    days = (week_start + timedelta(days=n) for n in range(7))
    return [d for d in days if d >= first and (last is None or d <= last)]


def week_number(goal: Meta, week_start: date) -> int | None:
    starts_on = goal.get("starts_on")
    if starts_on is None:
        return None
    n = (week_start - week_start_of(date.fromisoformat(starts_on))).days // 7 + 1
    return n if n >= 1 else None


def status_line(stats: Meta) -> str | None:
    """ "Week 2 of 13 · 3 of 5 this week" (SCREENS §10.1); None before the plan starts."""
    n = stats["week_number"]
    if n is None:
        return None
    line = f"Week {n} of {stats['weeks']}" if n <= stats["weeks"] else f"Week {n}"
    if stats["things"]:
        line += f" · {stats['things_done']} of {stats['things']} this week"
    return line


def _metric_week(
    meta: Meta, metric_type: str, days: list[date], values: dict[date, float]
) -> tuple[int, int, int, int]:
    """(planned, done, things, things done) for an at_least metric target this week."""
    n = len(days)
    planned = round_half_up(meta["est_minutes"] * n / 7)
    target = meta["target"]
    value = float(target["value"])
    logged = [values[d] for d in days if d in values]
    if target["per"] == "day":
        things = n
        met = sum(1 for v in logged if v >= value)
        if metric_type == "duration":
            achieved = sum(min(v, value) for v in logged) / 60
        else:
            achieved = planned * sum(min(1.0, v / value) for v in logged) / n
    else:
        things = 1
        scaled = value * n / 7
        total = sum(logged)
        met = 1 if total >= scaled else 0
        if metric_type == "duration":
            achieved = min(total, scaled) / 60
        else:
            achieved = planned * min(1.0, total / scaled)
    return planned, min(planned, round_half_up(achieved)), things, met


# ---------------------------------------------------------------- reading


async def _goal(session: AsyncSession, goal_id: uuid.UUID) -> Node:
    goal = await session.get(Node, goal_id)
    if goal is None or goal.deleted_at is not None or goal.type != "goal":
        raise NotFound(f"Goal {goal_id} doesn't exist.")
    return goal


def _version(goal: Node) -> int:
    return int((goal.metadata_ or {}).get("plan_version", 1))


async def _targets(session: AsyncSession, goals: list[Node]) -> dict[uuid.UUID, list[Meta]]:
    """Each goal's current targets' metadata (live, of the goal's plan version)."""
    out: dict[uuid.UUID, list[Meta]] = {g.id: [] for g in goals}
    if not goals:
        return out
    versions = {str(g.id): _version(g) for g in goals}
    rows = await session.scalars(
        select(Node)
        .where(
            Node.type == "target",
            Node.deleted_at.is_(None),
            Node.status != "archived",
            Node.metadata_["goal_id"].astext.in_(list(versions)),
        )
        .order_by(Node.created_at, Node.id)
    )
    for row in rows:
        meta = row.metadata_ or {}
        goal_id = str(meta["goal_id"])
        if int(meta.get("plan_version", 0)) == versions[goal_id]:
            # The node's id and title ride along for the week's items (P3-09); no plan
            # metadata uses those keys.
            out[uuid.UUID(goal_id)].append(meta | {"id": str(row.id), "title": row.title})
    return out


async def _day_values(
    session: AsyncSession, metric_ids: list[uuid.UUID], days: list[date], tz: tzinfo
) -> dict[uuid.UUID, dict[date, float]]:
    """Each metric's value per local day: the day's latest log (ties: last updated)."""
    out: dict[uuid.UUID, dict[date, float]] = {m: {} for m in metric_ids}
    if not metric_ids or not days:
        return out
    rows = await session.execute(
        select(Event.metric_id, Event.ts, Event.value_num)
        .where(
            Event.kind == "metric_log",
            Event.deleted_at.is_(None),
            Event.payload["status"].astext.is_distinct_from("proposed"),
            Event.metric_id.in_(metric_ids),
            Event.ts >= _local_midnight(days[0], tz),
            Event.ts < _local_midnight(days[-1] + timedelta(days=1), tz),
        )
        .order_by(Event.ts, Event.updated_at)
    )
    for metric_id, ts, value in rows:
        if metric_id is not None and value is not None:
            out[metric_id][_local_day(ts, tz)] = value  # later rows win
    return out


async def week(
    session: AsyncSession, goal_id: uuid.UUID, week_start: date, *, tz: tzinfo | None = None
) -> Meta:
    """A goal's numbers for one week: planned and done minutes, and the status line."""
    tz = tz or tzlocal()
    goal = await _goal(session, goal_id)
    goal_meta = goal.metadata_ or {}
    targets = (await _targets(session, [goal]))[goal.id]
    days = counted_days(goal_meta, week_start, tz)
    stats: Meta = {
        "week_number": week_number(goal_meta, week_start),
        "weeks": goal_meta.get("weeks"),
        "days": len(days),
        "planned_minutes": 0,
        "done_minutes": 0,
        "things": 0,
        "things_done": 0,
        "items": [],
    }
    if days:
        await _count_week(session, stats, goal_meta, targets, days, tz)
    stats["line"] = status_line(stats)
    return stats


async def _count_week(
    session: AsyncSession,
    stats: Meta,
    goal_meta: Meta,
    targets: list[Meta],
    days: list[date],
    tz: tzinfo,
) -> None:
    task_ids = [uuid.UUID(m["task_id"]) for m in targets if m.get("task_id")]
    tasks = {
        t.id: t
        for t in await session.scalars(
            select(Task).where(Task.id.in_(task_ids), Task.deleted_at.is_(None))
        )
    }
    done: set[tuple[uuid.UUID, str]] = set()
    if task_ids:
        rows = await session.execute(
            select(Event.task_id, Event.payload["occurrence_date"].astext).where(
                Event.kind == "task_done",
                Event.deleted_at.is_(None),
                Event.task_id.in_(task_ids),
                Event.payload["occurrence_date"].astext.is_not(None),
            )
        )
        done = {(task_id, day) for task_id, day in rows if task_id is not None}
    metric_ids = [
        uuid.UUID(m["metric_id"])
        for m in targets
        if m["kind"] == "metric" and m["target"].get("direction", "at_least") == "at_least"
    ]
    metrics = {
        m.id: m
        for m in await session.scalars(
            select(Metric).where(Metric.id.in_(metric_ids), Metric.deleted_at.is_(None))
        )
    }
    values = await _day_values(session, list(metrics), days, tz)

    def add(meta: Meta, planned: int, done_minutes: int, things: int, things_done: int) -> None:
        stats["planned_minutes"] += planned
        stats["done_minutes"] += done_minutes
        stats["things"] += things
        stats["things_done"] += things_done
        stats["items"].append(
            {
                "target_id": meta["id"],
                "title": meta["title"],
                "kind": meta["kind"],
                "planned_minutes": planned,
                "done_minutes": done_minutes,
                "things": things,
                "things_done": things_done,
            }
        )

    for meta in targets:
        kind = meta["kind"]
        task = tasks.get(uuid.UUID(meta["task_id"])) if meta.get("task_id") else None
        if kind == "action" and task is not None:
            occurrences = [o for d in days for o in occurrences_on(task, d)]
            own = [occurrence_of(task, d) for d in days]
            occurrences += [o for o in own if o is not None and o.skipped]
            finished = [o for o in occurrences if (task.id, o.original.isoformat()) in done]
            if occurrences:
                add(
                    meta,
                    sum(o.minutes or 0 for o in occurrences),
                    sum(o.minutes or 0 for o in finished),
                    len(occurrences),
                    len(finished),
                )
        elif kind == "once" and (task is not None or not meta.get("task_id")):
            if task is not None and task.status == "archived":
                continue
            due = (
                (task.due_date.isoformat() if task is not None and task.due_date else None)
                or meta.get("due_date")
                or goal_meta["starts_on"]
            )
            if date.fromisoformat(due) in days:
                is_done = task is not None and task.status == "done"
                minutes = meta["est_minutes"]
                add(meta, minutes, minutes if is_done else 0, 1, 1 if is_done else 0)
        elif kind == "metric":
            metric = metrics.get(uuid.UUID(meta["metric_id"]))
            if metric is not None:
                add(meta, *_metric_week(meta, metric.type, days, values[metric.id]))


async def busy_minutes(session: AsyncSession, week_start: date, *, tz: tzinfo | None = None) -> int:
    """Busy calendar time in the week, in minutes: timed busy events, clipped to the week."""
    tz = tz or tzlocal()
    start = _local_midnight(week_start, tz)
    end = _local_midnight(week_start + timedelta(days=7), tz)
    overlap = func.least(CalendarEvent.ends_at, end) - func.greatest(CalendarEvent.starts_at, start)
    seconds = func.extract("epoch", overlap)
    total = await session.scalar(
        select(func.coalesce(func.sum(seconds), 0)).where(
            and_(
                CalendarEvent.deleted_at.is_(None),
                CalendarEvent.busy.is_(True),
                CalendarEvent.all_day.is_(False),
                CalendarEvent.starts_at < end,
                CalendarEvent.ends_at > start,
            )
        )
    )
    return round_half_up(float(total or 0) / 60)


def _window_ranges(
    window: FreeWindow, week_start: date, tz: tzinfo
) -> list[tuple[datetime, datetime]]:
    """The week's free stretches, in UTC: weekdays Monday to Friday, weekends Saturday and
    Sunday (D-098d)."""
    ranges = []
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        stretch = window.weekends if offset >= 5 else window.weekdays
        if stretch is None:
            continue
        start = datetime.combine(day, time.fromisoformat(stretch.start), tzinfo=tz)
        end = datetime.combine(day, time.fromisoformat(stretch.end), tzinfo=tz)
        ranges.append((start.astimezone(UTC), end.astimezone(UTC)))
    return ranges


async def free_minutes(
    session: AsyncSession, week_start: date, window: FreeWindow, *, tz: tzinfo | None = None
) -> int:
    """The week's free time for goals (D-098d, P3-11): the free window, minus the calendar's
    busy time inside it. Overlapping events count once."""
    tz = tz or tzlocal()
    ranges = _window_ranges(window, week_start, tz)
    if not ranges:
        return 0
    first, last = ranges[0][0], ranges[-1][1]
    rows = await session.execute(
        select(CalendarEvent.starts_at, CalendarEvent.ends_at).where(
            CalendarEvent.deleted_at.is_(None),
            CalendarEvent.busy.is_(True),
            CalendarEvent.all_day.is_(False),
            CalendarEvent.starts_at < last,
            CalendarEvent.ends_at > first,
        )
    )
    busy = sorted((s, e) for s, e in rows if s is not None and e is not None)
    seconds = 0.0
    for start, end in ranges:
        free = (end - start).total_seconds()
        cursor = start
        for b_start, b_end in busy:  # the union of busy time inside the stretch
            lo, hi = max(b_start, cursor), min(b_end, end)
            if hi > lo:
                free -= (hi - lo).total_seconds()
                cursor = hi
        seconds += free
    return round_half_up(seconds / 60)


async def week_total(
    session: AsyncSession, week_start: date, *, tz: tzinfo | None = None
) -> int | None:
    """The hours a week for all goals, in minutes: with a free window, this week's free time
    (the window minus busy time); without one, the typed total (D-094, D-098d)."""
    window = await settings.goal_free_window(session)
    if window is not None:
        return await free_minutes(session, week_start, window, tz=tz)
    return await settings.goal_week_minutes(session)


async def fit(
    session: AsyncSession, goal_id: uuid.UUID, week_start: date, *, tz: tzinfo | None = None
) -> Meta:
    """Does this goal's plan fit? Against its own hours, and with every running goal against
    the hours a week for all goals (D-094). For the worker's prompts; the app computes its own.
    """
    tz = tz or tzlocal()
    goal = await _goal(session, goal_id)
    others = await _running_goals(session, exclude=goal.id)
    targets = await _targets(session, [goal, *others])
    planned = plan_minutes(targets[goal.id])
    goal_minutes: int = (goal.metadata_ or {}).get("weekly_minutes") or 0  # none in a draft
    all_goals = planned + sum(plan_minutes(targets[g.id]) for g in others)
    week_minutes = await week_total(session, week_start, tz=tz)
    over_all = None if week_minutes is None else max(0, all_goals - week_minutes)
    return {
        "planned_minutes": planned,
        "goal_minutes": goal_minutes,
        "over_minutes": max(0, planned - goal_minutes),
        "all_goals_minutes": all_goals,
        "week_minutes": week_minutes,
        "all_goals_over_minutes": over_all,
        "busy_minutes": await busy_minutes(session, week_start, tz=tz),
    }


async def _running_goals(session: AsyncSession, *, exclude: uuid.UUID | None = None) -> list[Node]:
    rows = await session.scalars(
        select(Node)
        .where(Node.type == "goal", Node.deleted_at.is_(None), Node.status == "active")
        .order_by(Node.created_at, Node.id)
    )
    return [g for g in rows if g.id != exclude and _running(g.metadata_ or {})]


async def running_goals(session: AsyncSession) -> list[Meta]:
    """The goals running now, with the hours each was given and its plan's hours a week
    (for the goal prompts, P3-04)."""
    goals = await _running_goals(session)
    targets = await _targets(session, goals)
    return [
        {
            "id": str(g.id),
            "title": g.title,
            "weekly_minutes": (g.metadata_ or {}).get("weekly_minutes") or 0,
            "planned_minutes": plan_minutes(targets[g.id]),
        }
        for g in goals
    ]


def _running(meta: Meta) -> bool:
    return (
        meta.get("starts_on") is not None
        and meta.get("paused_at") is None
        and meta.get("finished_at") is None
    )
