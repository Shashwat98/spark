"""The laptop's plan proposals for a goal (P3-05, D-095, D-098a, D-103).

The `plan_goal` job asks the model for a plan and saves it here as **suggested** nodes (the
plan engine's `build(..., status="suggested")`), which sync to the device like Distill's
proposals: the person edits them there (they stay suggested) and starts the plan offline.

- **Context:** the goal, the other running goals' plans, open one-off tasks and live
  metrics (those in the goal's area; all of them for a goal without one). The model refers
  to tasks and metrics by short labels (`T3`, `M2`), never ids; a label that wasn't offered
  fails validation, so no invented id can reach the plan. Private nodes are never offered.
- **A new proposal replaces the current one** (a trim, or asking again): the unstarted
  milestones and targets of the current plan version are archived, the new ones written.
- **The goal says what happened** in `metadata.proposal` (server-owned, like Distill's
  answer on an entry): the job, its hours a week, whether it was trimmed automatically and
  whether it's still over the goal's hours. The device works the fit out itself (P3-03);
  this is for the screen to tell "waiting" from "here's your plan".
"""

import math
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Area, Edge, Metric, Node, Task, Tracker
from app.services import goals
from app.stats import goals as stats

NAMESPACE = uuid.UUID("5e0c2f8a-91b4-4d7e-a3c6-2b8f17d94e05")
LAPTOP = "laptop"
MAX_TASKS = 30  # open one-offs offered for reuse, most recently touched first
SLACK = 1.1  # a first plan more than 10% over the goal's hours is trimmed once (D-103)
DURATION = "duration"  # stored in seconds; the model speaks in minutes


@dataclass
class Offered:
    """What the model may refer to, by label."""

    tasks: dict[str, Task] = field(default_factory=dict)  # "T1" → task
    metrics: dict[str, Metric] = field(default_factory=dict)  # "M1" → metric
    metric_names: dict[str, str] = field(default_factory=dict)  # "M1" → "Sleep › Hours"


@dataclass
class Context:
    goal: Node
    area: str | None
    others: list[str]  # "Learn Spanish: 3 h a week given · Lessons (2 h), Reading (1 h)"
    offered: Offered
    current: list[Node]  # the current version's milestones and targets (for a trim)


def proposal_id(job_id: uuid.UUID, kind: str, n: int) -> str:
    return str(uuid.uuid5(NAMESPACE, f"{job_id}\n{kind}\n{n}"))


def over_slack(planned: int, weekly: int) -> bool:
    return planned > weekly * SLACK


def hours(minutes: float) -> str:
    """Minutes as the companion says hours: 90 → "1.5 h", 240 → "4 h"."""
    value = round(minutes / 60, 1)
    return f"{value:g} h"


# ---------------------------------------------------------------- reading


def skip_reason(goal: Node | None) -> str | None:
    """Why there's nothing to plan, or None."""
    if goal is None or goal.deleted_at is not None or goal.type != "goal":
        return "gone"
    meta = goal.metadata_ or {}
    if meta.get("draft"):
        return "draft"
    if meta.get("starts_on") is not None:
        return "started"
    if goal.status == "archived":
        return "gone"
    return None


def _version(node: Node) -> int:
    return int((node.metadata_ or {}).get("plan_version", 1))


async def plan_nodes(session: AsyncSession, goal: Node) -> list[Node]:
    """The goal's live milestones and targets of its current plan version."""
    rows = await session.scalars(
        select(Node)
        .where(
            Node.type.in_(("milestone", "target")),
            Node.deleted_at.is_(None),
            Node.status != "archived",
            Node.metadata_["goal_id"].astext == str(goal.id),
        )
        .order_by(Node.created_at, Node.id)
    )
    version = _version(goal)
    return [n for n in rows if (n.metadata_ or {}).get("plan_version") == version]


async def _others(session: AsyncSession, goal: Node) -> list[str]:
    lines = []
    for other in await stats._running_goals(session, exclude=goal.id):
        if other.private:
            continue
        given = (other.metadata_ or {}).get("weekly_minutes") or 0
        targets = [n for n in await plan_nodes(session, other) if n.type == "target"]
        parts = [
            f"{t.title} ({hours(t.metadata_['est_minutes'])})"
            for t in targets
            if t.metadata_.get("kind") != "once"
        ]
        line = f"{other.title}: {hours(given)} a week given"
        lines.append(line + (" · " + ", ".join(parts) if parts else ""))
    return lines


async def _offered(session: AsyncSession, goal: Node) -> Offered:
    offered = Offered()
    tasks = await session.scalars(
        select(Task)
        .where(
            Task.deleted_at.is_(None),
            Task.status == "open",
            Task.rrule.is_(None),
            Task.goal_id.is_(None) | (Task.goal_id == goal.id),
        )
        .order_by(Task.updated_at.desc(), Task.id)
        .limit(MAX_TASKS)
    )
    for n, task in enumerate(tasks, 1):
        offered.tasks[f"T{n}"] = task
    metrics = await session.execute(
        select(Metric, Tracker.name)
        .join(Tracker, Tracker.id == Metric.tracker_id)
        .where(
            Metric.deleted_at.is_(None),
            Metric.archived_at.is_(None),
            Metric.type.in_(("number", DURATION)),
            Tracker.deleted_at.is_(None),
            Tracker.archived_at.is_(None),
            # A goal is offered its own area's metrics (a career goal got "Words written"
            # from Writing in the first real-model run); a goal without an area, all of them.
            (Tracker.area_id == goal.area_id) if goal.area_id is not None else true(),
        )
        .order_by(Tracker.name, Metric.sort_order.nulls_last(), Metric.name, Metric.id)
    )
    for n, (metric, tracker) in enumerate(metrics, 1):
        label = f"M{n}"
        offered.metrics[label] = metric
        offered.metric_names[label] = (
            metric.name if metric.name == tracker else f"{tracker} › {metric.name}"
        )
    return offered


async def context(session: AsyncSession, goal: Node) -> Context:
    area = await session.get(Area, goal.area_id) if goal.area_id else None
    return Context(
        goal=goal,
        area=area.name if area is not None and area.deleted_at is None else None,
        others=await _others(session, goal),
        offered=await _offered(session, goal),
        current=await plan_nodes(session, goal),
    )


# ---------------------------------------------------------------- the model's answer


_LABEL = re.compile(r"^\s*\[?[MT]\d+\]?\s*[:›-]\s*")


def clean_title(title: str) -> str:
    """A title without a label the model copied in ("M1: Running › Distance")."""
    return _LABEL.sub("", title).strip() or title


_SMALL_WORDS = {"the", "and", "for", "you", "your", "plan", "next", "week", "about", "with"}


def title_words(title: str) -> set[str]:
    words = (w.strip(".,;:!?()\"'") for w in title.casefold().split())
    return {w for w in words if len(w) > 2 and w not in _SMALL_WORDS}


def task_named(title: str, tasks: dict[str, Task]) -> str | None:
    """The label of the open task a step names without its label, so it isn't made twice.
    Close to its whole title, numbers included, because the step takes the task's name:
    "Book doctor appointment" isn't "Book dentist appointment"."""
    words, numbers = title_words(title), set(re.findall(r"\d+", title))
    for label, task in tasks.items():
        other = title_words(task.title)
        if (
            words
            and other
            and len(words & other) / max(len(words), len(other)) >= 0.75
            and numbers == set(re.findall(r"\d+", task.title))
        ):
            return label
    return None


class UnknownLabel(ValueError):
    """The model referred to something it wasn't offered, or gave a value that can't be."""


def rule_for(days: Sequence[str]) -> str:
    if len(set(days)) == 7:
        return "FREQ=DAILY"
    order = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    return "FREQ=WEEKLY;BYDAY=" + ",".join(d for d in order if d in set(days))


def periods(today: date, weeks: int, count: int) -> list[tuple[date, date]]:
    """The goal's timeframe from today, split into `count` back-to-back stretches."""
    days = weeks * 7
    out = []
    for i in range(count):
        start = today + timedelta(days=math.floor(days * i / count))
        end = today + timedelta(days=math.floor(days * (i + 1) / count) - 1)
        out.append((start, end))
    return out


def to_plan(ctx: Context, out: dict[str, Any], *, job_id: uuid.UUID, today: date) -> goals.Plan:
    """The model's answer (validated `PlanOut`, as a dict) as plan rows for `goals.build`.
    Raises UnknownLabel for a task or metric it wasn't offered."""
    goal = ctx.goal
    meta = goal.metadata_ or {}
    goal_id, version = str(goal.id), _version(goal)
    common = {"goal_id": goal_id, "plan_version": version}
    milestones = []
    for n, (milestone, (start, end)) in enumerate(
        zip(out["milestones"], periods(today, meta["weeks"], len(out["milestones"])), strict=True)
    ):
        milestones.append(
            {
                "id": proposal_id(job_id, "milestone", n),
                "title": milestone["title"],
                "metadata": common
                | {"period_start": start.isoformat(), "period_end": end.isoformat()},
            }
        )
    targets: list[dict[str, Any]] = []
    for n, weekly in enumerate(out["actions"]):
        target_meta = {
            "kind": "action",
            "rrule": rule_for(weekly["days"]),
            "est_minutes": weekly["minutes_each"] * len(set(weekly["days"])),  # a week's
        }
        targets.append(
            {
                "id": proposal_id(job_id, "action", n),
                "title": clean_title(weekly["title"]),
                "metadata": common | target_meta,
            }
        )
    for n, weekly in enumerate(out["metric_targets"]):
        label = weekly["metric"]
        metric = ctx.offered.metrics.get(label)
        if metric is None:
            raise UnknownLabel(
                f"metric_targets[{n}].metric: {label!r} isn't one of the metrics listed "
                f"({', '.join(ctx.offered.metrics) or 'none: leave metric_targets empty'})"
            )
        if metric.type == DURATION and weekly["minutes_a_week"] > 0:
            # The time it asks for is the time it takes: more than three times that is a
            # mix-up of units (P3-06's walk-through got 7200 for "2 h a week", in seconds).
            per_week = weekly["value"] * (7 if weekly["per"] == "day" else 1)
            if per_week > 3 * weekly["minutes_a_week"]:
                raise UnknownLabel(
                    f"metric_targets[{n}].value: {weekly['value']:g} minutes a {weekly['per']} "
                    f"doesn't match minutes_a_week {weekly['minutes_a_week']}; a duration's "
                    "value is in minutes"
                )
        value = weekly["value"] * (60 if metric.type == DURATION else 1)
        target_meta = {
            "kind": "metric",
            "metric_id": str(metric.id),
            "target": {"value": value, "per": weekly["per"], "direction": weekly["direction"]},
            "est_minutes": weekly["minutes_a_week"],
        }
        targets.append(
            {
                "id": proposal_id(job_id, "metric", n),
                "title": clean_title(weekly["title"]),
                "metadata": common | target_meta,
            }
        )
    free = dict(ctx.offered.tasks)  # open tasks no step has taken; labels given come first
    for once in out["first_week"]:
        free.pop(once.get("task") or "", None)
    for n, once in enumerate(out["first_week"]):
        target_meta = {"kind": "once", "est_minutes": once["minutes"]}
        title = clean_title(once["title"])
        label = once.get("task")
        if label is None:
            label = task_named(title, free)
            free.pop(label or "", None)
        if label is not None:
            task = ctx.offered.tasks.get(label)
            if task is None:
                raise UnknownLabel(
                    f"first_week[{n}].task: {label!r} isn't one of the open tasks "
                    f"listed ({', '.join(ctx.offered.tasks) or 'there are none'})"
                )
            target_meta["task_id"] = str(task.id)
            title = task.title  # linked, not copied: it keeps its own name
        targets.append(
            {
                "id": proposal_id(job_id, "once", n),
                "title": title,
                "metadata": common | target_meta,
            }
        )
    reused = [t["metadata"].get("task_id") for t in targets if t["metadata"].get("task_id")]
    if len(reused) != len(set(reused)):
        raise UnknownLabel("first_week: each open task can be reused once")
    return {
        "goal": {
            "id": goal_id,
            "title": goal.title,
            "area_id": str(goal.area_id) if goal.area_id else None,
            "metadata": meta,
        },
        "milestones": milestones,
        "targets": targets,
        "metrics": [
            {"id": str(m.id), "type": m.type, "target": m.target, "deleted_at": None}
            for m in ctx.offered.metrics.values()
        ],
    }


def planned_minutes(plan: goals.Plan) -> int:
    return stats.plan_minutes([t["metadata"] for t in plan["targets"]])


# ---------------------------------------------------------------- saving


async def save(
    session: AsyncSession,
    ctx: Context,
    ops: list[goals.Op],
    proposal: dict[str, Any],
    now: datetime,
) -> None:
    """Archive the current unstarted plan, write the new suggested nodes and links, and
    note the proposal on the goal. `ops` come from `goals.build` (its goal create is skipped:
    the goal is the device's)."""
    for node in ctx.current:
        node.status = "archived"
        node.updated_at = now
    for op in ops:
        if op["table"] == "nodes" and op["id"] == str(ctx.goal.id):
            continue
        values = op["set"]
        if op["table"] == "nodes":
            session.add(
                Node(
                    id=uuid.UUID(op["id"]),
                    created_at=now,
                    updated_at=now,
                    origin_device=LAPTOP,
                    type=values["type"],
                    title=values["title"],
                    body=values["body"],
                    status=values["status"],
                    area_id=ctx.goal.area_id,
                    private=False,
                    source_url=None,
                    metadata_=values["metadata"],
                )
            )
        else:
            await session.flush()  # the nodes first: edges point at them
            session.add(
                Edge(
                    id=uuid.UUID(op["id"]),
                    created_at=now,
                    updated_at=now,
                    origin_device=LAPTOP,
                    src=uuid.UUID(values["src"]),
                    dst=uuid.UUID(values["dst"]),
                    type=values["type"],
                    status=values["status"],
                )
            )
    # Server-owned, like Distill's answer: the person's updated_at stays theirs.
    ctx.goal.metadata_ = (ctx.goal.metadata_ or {}) | {"proposal": proposal}
    await session.flush()
