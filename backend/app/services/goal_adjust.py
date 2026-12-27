"""Weekly adjust on the laptop (P3-09, SCREENS §10.4, D-093, D-096, D-107).

Two interactive jobs the app asks for and polls. Neither writes anything: the device shows
what they return and, on one tap, writes the plan's next version itself (`adjustGoal`), so
Weekly adjust works offline apart from these two.

- **`adjust_note`:** a kind note about the week (Monday to Sunday) that leads with what got
  done, narrating numbers worked out here in SQL (`stats.week`, never the model), plus up to
  three one-off actions for next week (D-096), which may reuse an open task by label, as
  `plan_goal` does (D-103).
- **`lighten_week`:** when the hours free next week are fewer than the plan's, a specific
  lighter version of its weekly targets: fewer days or shorter sessions for an action, a
  smaller amount for a metric target. Targets are offered as `W1…`; the hours are counted
  here and must fit. Nothing is dropped, so "Back to the full plan" can restore it all.
"""

import math
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Metric, Node
from app.services import goal_proposals as proposals
from app.services import goal_slots, goals
from app.services.companion import GUILT
from app.stats import goals as stats

MAX_NEXT = 3  # one-offs proposed for next week
WEEK_DAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


class Refused(ValueError):
    """The model's answer can't be used as it stands; the message says what to fix."""


def skip_reason(goal: Node | None) -> str | None:
    """Why there's nothing to adjust, or None."""
    if goal is None or goal.deleted_at is not None or goal.type != "goal":
        return "gone"
    meta = goal.metadata_ or {}
    if meta.get("draft") or meta.get("starts_on") is None:
        return "not_started"
    if meta.get("finished_at") is not None or goal.status == "archived":
        return "finished"
    return None


# "0 of 11", "none of", "zero": counting what didn't happen, with no guilt word to catch.
NOTHING = re.compile(r"\b(?:0|zero|none)\s+(?:of|out of)\b|\bzero\b|\bnothing (?:was|got)\b", re.I)


def guard(text: str, field: str) -> str:
    """No guilt words (the companion's list, CLAUDE.md), and no counting of what didn't
    happen; the model is asked again if so."""
    if bad := GUILT.search(text):
        raise Refused(f"{field}: leave out the word {bad.group(0)!r}; say what happened, kindly")
    if bad := NOTHING.search(text):
        raise Refused(
            f"{field}: leave out {bad.group(0)!r}; "
            "don't count what didn't happen, look ahead kindly"
        )
    return text.strip()


# ---------------------------------------------------------------- adjust_note

NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def numbers_from(text: str, facts: str) -> None:
    """Every number in the note is one of the week's facts (numbers come from SQL; the model
    once turned a quiet week's planned hours into hours done, D-107)."""
    allowed = set(NUMBER.findall(facts))
    for found in NUMBER.findall(text):
        if found not in allowed:
            raise Refused(
                f"note: {found!r} isn't one of this week's numbers; use a number only as the "
                "week's lines give it, or none"
            )


# With nothing done there is nothing to narrate: the model said such a week was "completed"
# in 3 of 5 evals (D-116), so its note is replaced by this one.
QUIET_NOTE = "Next week is open. One small step is enough to start with."


def item_line(item: dict[str, Any]) -> str:
    """One line of the week for the prompt: what was planned and what got done."""
    title, done, things = item["title"], item["things_done"], item["things"]
    if item["kind"] == "once":
        return f"{title}: {'done' if done else 'not started'} (a one-off)"
    if done == things:
        return f"{title}: all {things} done"
    if done == 0:
        return f"{title}: not started this week ({things} planned)"
    return f"{title}: {done} of {things} done"


@dataclass
class NoteFacts:
    week: dict[str, Any]  # `stats.week` for the week, items included
    lines: list[str]
    open_once: list[str]  # this week's one-offs not started: the person may carry them over


async def note_facts(session: AsyncSession, goal: Node, week_start: date) -> NoteFacts:
    week = await stats.week(session, goal.id, week_start)
    items = week["items"]
    return NoteFacts(
        week=week,
        lines=[item_line(i) for i in items],
        open_once=[i["title"] for i in items if i["kind"] == "once" and not i["things_done"]],
    )


def without_own_tasks(ctx: proposals.Context) -> proposals.Context:
    """Open tasks offered for next week, relabelled: none of this goal's own (its unstarted
    one-offs are the person's to carry over, not the model's to propose again)."""
    free = [t for t in ctx.offered.tasks.values() if t.goal_id is None]
    ctx.offered.tasks = {f"T{n}": task for n, task in enumerate(free, 1)}
    return ctx


MAX_ONCE_MINUTES = 120  # a one-off for next week is small (the prompt says so; checked here)
_words = proposals.title_words


def _same(a: set[str], b: set[str]) -> bool:
    """The same thing, maybe reworded: most of the shorter title's words are in the other
    ("Select the three songs you plan to play" and "Pick the three songs")."""
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= 0.6


def next_week(ctx: proposals.Context, out: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Next week's one-offs from the model: titles cleaned, a reused task by its real id (also
    when the model names an open task without its label, so it isn't made twice). A
    title that is already one of the plan's targets, even reworded, is left out (an unstarted
    one-off is the person's to carry over, a weekly one repeats by itself), and so is one over
    two hours. The model is told both; on the real model it still proposes them, even when
    sent back, and refusing would lose the note too (docs/evals/adjust-results.md)."""
    result: list[dict[str, Any]] = []
    used: set[str] = set()
    planned = [_words(n.title) for n in ctx.current if n.type == "target" and n.deleted_at is None]
    for n, once in enumerate(out):
        label = once.get("task")
        task_id = None
        if label:
            task = ctx.offered.tasks.get(label)
            if task is None or label in used:
                raise Refused(
                    f"next_week[{n}].task: {label!r} isn't one of the open tasks listed, "
                    "or is used twice; leave task empty for a new action"
                )
            used.add(label)
            task_id = str(task.id)
        title = guard(proposals.clean_title(once["title"]), f"next_week[{n}].title")
        if once["minutes"] > MAX_ONCE_MINUTES or any(_same(_words(title), p) for p in planned):
            continue
        if task_id is None:  # one of the open tasks, named but not labelled: link it
            for other, task in ctx.offered.tasks.items():
                if other not in used and _same(_words(title), _words(task.title)):
                    used.add(other)
                    task_id = str(task.id)
                    break
        result.append({"title": title, "minutes": once["minutes"], "task_id": task_id})
    return result


# ---------------------------------------------------------------- lighten_week


@dataclass
class Weekly:
    """A weekly target offered to the model by label."""

    node: Node
    metric: Metric | None  # a metric target's metric

    @property
    def meta(self) -> dict[str, Any]:
        return self.node.metadata_ or {}


async def weekly_targets(session: AsyncSession, goal: Node) -> dict[str, Weekly]:
    """The current version's recurring actions and `at_least` metric targets, as W1, W2…"""
    out: dict[str, Weekly] = {}
    for node in await proposals.plan_nodes(session, goal):
        meta = node.metadata_ or {}
        if node.type != "target" or meta.get("kind") == "once":
            continue
        metric = None
        if meta["kind"] == "metric":
            if (meta.get("target") or {}).get("direction", "at_least") != "at_least":
                continue  # a limit takes no time
            metric = await session.get(Metric, meta["metric_id"])
            if metric is None:
                continue
        elif not meta.get("rrule"):
            continue
        out[f"W{len(out) + 1}"] = Weekly(node, metric)
    return out


_DAYS = re.compile(r"BYDAY=([A-Z,]+)")


def days_of(rule: str) -> list[str]:
    if "FREQ=DAILY" in rule:
        return list(WEEK_DAYS)
    found = _DAYS.search(rule)
    return found.group(1).split(",") if found else ["MO"]


def weekly_line(label: str, weekly: Weekly) -> str:
    meta = weekly.meta
    if meta["kind"] == "action":
        each = goals.minutes_each(meta["est_minutes"], meta["rrule"]) or meta["est_minutes"]
        days = " ".join(days_of(meta["rrule"]))
        week = meta["est_minutes"]
        return (
            f"{label} (an action; change with days and minutes_each): {weekly.node.title}, "
            f"{each} min each time on {days} ({week} min a week)"
        )
    target = meta["target"]
    duration = weekly.metric is not None and weekly.metric.type == proposals.DURATION
    value = target["value"] / 60 if duration else target["value"]
    unit = "minutes" if duration else (weekly.metric.unit if weekly.metric else None) or "count"
    return (
        f"{label} (a metric target; change with value and minutes_a_week): "
        f"{weekly.node.title}, {value:g} {unit} a {target['per']} "
        f"({meta['est_minutes']} min a week)"
    )


def full_shape(meta: dict[str, Any]) -> dict[str, Any]:
    """What the target looked like before any lighter week (kept from the first one)."""
    if meta.get("full"):
        return dict(meta["full"])
    shape: dict[str, Any] = {"est_minutes": meta["est_minutes"]}
    if meta["kind"] == "action":
        shape["rrule"] = meta["rrule"]
    else:
        shape["target"] = meta["target"]
    return shape


@dataclass
class _Shape:
    """One weekly target's shape for next week: an action's days and minutes each, or a
    metric target's value (stored units) and minutes a week."""

    minutes: int
    days: list[str] | None = None
    each: int | None = None
    value: float | None = None

    def scaled(self, factor: float) -> "_Shape":
        """Smaller by `factor`, in 5-minute steps, never under 5 minutes."""
        if self.days is not None and self.each is not None:
            each = max(5, math.floor(self.each * factor / 5) * 5)
            return _Shape(each * len(self.days), self.days, each)
        minutes = max(5, math.floor(self.minutes * factor / 5) * 5)
        assert self.value is not None
        return _Shape(minutes, value=self.value * minutes / max(self.minutes, 1))


def lighter(
    weekly: dict[str, Weekly], out: list[dict[str, Any]], free_minutes: int
) -> tuple[list[dict[str, Any]], int, int]:
    """The changed targets (as `adjust` takes them), the plan's minutes now, and after.

    The model gives the lighter week's shape (which days, which things smaller); the sums
    are counted here. A shape still over the free minutes is scaled down evenly to fit, in
    5-minute steps (a small model doesn't add up reliably; numbers come from code, D-107).
    A label given twice keeps its last answer. Raises Refused when a label wasn't offered,
    a change doesn't fit its kind or makes something bigger, or nothing can fit.
    """
    now: dict[str, _Shape] = {}
    for label, w in weekly.items():
        meta = w.meta
        if meta["kind"] == "action":
            days = days_of(meta["rrule"])
            each = goals.minutes_each(meta["est_minutes"], meta["rrule"]) or meta["est_minutes"]
            now[label] = _Shape(meta["est_minutes"], days, each)
        else:
            now[label] = _Shape(meta["est_minutes"], value=float(meta["target"]["value"]))
    shapes = dict(now)
    for n, change in enumerate(out):
        label = change["target"]
        found = weekly.get(label)
        if found is None:
            raise Refused(f"targets[{n}].target: {label!r} isn't one of {', '.join(weekly)}")
        meta = found.meta
        if meta["kind"] == "action":
            if not change.get("days") or not change.get("minutes_each"):
                raise Refused(f"targets[{n}]: {label} is an action; give days and minutes_each")
            days = [d for d in WEEK_DAYS if d in set(change["days"])]
            if meta.get("start_time"):  # it has a time: shortened, not moved (P3-13, D-113)
                days = goal_slots.fewer_days(days_of(meta["rrule"]), days)
            shape = _Shape(change["minutes_each"] * len(days), days, change["minutes_each"])
        else:
            duration = found.metric is not None and found.metric.type == proposals.DURATION
            value: float | None = change.get("value")
            minutes: int | None = change.get("minutes_a_week")
            if value is None and minutes is None:
                raise Refused(
                    f"targets[{n}]: {label} is a metric target; give value and minutes_a_week"
                )
            # One of the two given: the other follows in proportion.
            current = now[label]
            assert current.value is not None
            if value is None:
                assert minutes is not None
                value = current.value * minutes / max(current.minutes, 1)
            else:
                value *= 60 if duration else 1
            if minutes is None:
                minutes = stats.round_half_up(current.minutes * value / current.value)
            if value > current.value:
                raise Refused(f"targets[{n}]: {label} would be bigger than now; make it lighter")
            shape = _Shape(minutes, value=value)
        if shape.minutes > now[label].minutes:
            raise Refused(f"targets[{n}]: {label} would take more time than now; make it lighter")
        shapes[label] = shape
    before = sum(s.minutes for s in now.values())
    after = sum(s.minutes for s in shapes.values())
    if after > free_minutes:
        factor = free_minutes / after
        shapes = {label: shape.scaled(factor) for label, shape in shapes.items()}
        after = sum(s.minutes for s in shapes.values())
    if after > free_minutes:
        raise Refused(
            f"even the smallest version comes to {after} min a week, more than the "
            f"{free_minutes} min free; use fewer days"
        )
    if after >= before:
        raise Refused("that isn't lighter than the plan; change at least one target")
    changes: list[dict[str, Any]] = []
    for label, shape in shapes.items():
        if shape == now[label]:
            continue
        found = weekly[label]
        meta = found.meta
        edits: dict[str, Any] = {"full": full_shape(meta), "est_minutes": shape.minutes}
        if shape.days is not None:
            edits["rrule"] = proposals.rule_for(shape.days)
        else:
            assert shape.value is not None
            duration = found.metric is not None and found.metric.type == proposals.DURATION
            # seconds for a duration; a count or a measure to one decimal
            value = stats.round_half_up(shape.value) if duration else round(shape.value, 1)
            edits["target"] = meta["target"] | {"value": value}
        changes.append({"id": str(found.node.id), "title": found.node.title, "metadata": edits})
    return changes, before, after


_DAY_NAMES = dict(zip(WEEK_DAYS, ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"), strict=True))


def lighter_summary(weekly: dict[str, Weekly], changes: list[dict[str, Any]]) -> str:
    """The lighter week in words, from the shapes the person would get. The model's own
    summary was written before the sums were made to fit, so it could be untrue (D-116)."""
    by_id = {str(w.node.id): w for w in weekly.values()}
    parts = []
    for change in changes:
        found, new = by_id[change["id"]], change["metadata"]
        old = found.meta
        if old["kind"] == "action":
            days = days_of(new["rrule"])
            each = goals.minutes_each(new["est_minutes"], new["rrule"])
            was = goals.minutes_each(old["est_minutes"], old["rrule"])
            if days == days_of(old["rrule"]):
                said = f"{each} min instead of {was}"
            elif len(days) == 7:
                said = f"every day, {each} min"
            else:
                names = [_DAY_NAMES[d] for d in days]
                on = " and ".join(p for p in (", ".join(names[:-1]), names[-1]) if p)
                said = f"{on}, {each} min" + (" each" if len(days) > 1 else "")
        else:
            duration = found.metric is not None and found.metric.type == proposals.DURATION
            scale = 60 if duration else 1
            value, was_value = (round(m["target"]["value"] / scale, 1) for m in (new, old))
            unit = "min" if duration else (found.metric.unit if found.metric else None)
            said = f"{value:g} instead of {was_value:g}{f' {unit}' if unit else ''}"
            said += f" a {old['target']['per']}"
        parts.append(f"{found.node.title}: {said}.")
    return " ".join(parts)


def next_monday(week_start: date) -> date:
    return week_start + timedelta(days=7)
