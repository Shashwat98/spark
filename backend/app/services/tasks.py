"""Tasks: one-off and recurring, completion, and Today's list (P1-06).

A recurring task is one row with `starts_on` (the rule's DTSTART) and an RFC 5545
`rrule`; occurrences are computed, never stored. Completing an occurrence is a
`task_done` event with `payload.occurrence_date`. "Still open" lists earlier one-off
tasks that aren't done; recurring tasks never carry over (D-029).

One occurrence can be moved, resized or skipped ("This one", P3-14, D-114): `exceptions`
says so by the occurrence's original day. That day stays its name everywhere, in
`occurrence_date` and in Google. `occurs_on` answers for the rule alone; `occurrences_on`
says what's really on a day.
"""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any

from dateutil.rrule import rrule, rrulestr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Area, Event, Node, Task
from app.schemas.tasks import DayChange, TaskComplete, TaskCreate, TaskPatch
from app.services.common import get_live, insert, now, stamps, tombstone
from app.services.errors import Conflict, Invalid

# Day-level recurrence only: tasks have dates, not times.
_FREQUENCIES = {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"}
_TIME_PARTS = {"BYHOUR", "BYMINUTE", "BYSECOND"}


# ---------------------------------------------------------------- recurrence rules


def _rule_parts(text: str) -> dict[str, str]:
    parts: dict[str, str] = {}
    for part in text.split(";"):
        key, sep, value = part.partition("=")
        if not sep or not key or not value:
            raise Invalid(f"“{text}” isn't a valid repeat rule.")
        parts[key] = value
    return parts


def normalise_rrule(text: str) -> str:
    """Upper-case, drop an optional "RRULE:" prefix, and check it's a day-level rule."""
    rule = text.strip().upper().removeprefix("RRULE:")
    if "\n" in rule or "DTSTART" in rule:
        raise Invalid("Send the repeat rule without DTSTART; the start date goes in starts_on.")
    parts = _rule_parts(rule)
    if parts.get("FREQ") not in _FREQUENCIES:
        raise Invalid("Tasks repeat daily, weekly, monthly or yearly.")
    if _TIME_PARTS & parts.keys():
        raise Invalid("Tasks repeat on days, not at times of day.")
    return rule


def parse_rrule(text: str, starts_on: date) -> rrule:
    try:
        parsed = rrulestr(normalise_rrule(text), dtstart=datetime.combine(starts_on, time()))
    except ValueError as exc:
        raise Invalid(f"“{text}” isn't a valid repeat rule: {exc}.") from exc
    if not isinstance(parsed, rrule):
        raise Invalid("Use a single repeat rule.")
    return parsed


def occurs_on(task: Task, day: date) -> bool:
    """Whether a recurring task has an occurrence on `day`."""
    if task.rrule is None or task.starts_on is None or day < task.starts_on:
        return False
    midnight = datetime.combine(day, time())
    return bool(parse_rrule(task.rrule, task.starts_on).between(midnight, midnight, inc=True))


@dataclass(frozen=True)
class Occurrence:
    """One occurrence of a recurring task, where it really is."""

    original: date  # the rule's day: the occurrence's name
    day: date
    start_time: time | None
    minutes: int | None
    skipped: bool = False


def occurrence_of(task: Task, original: date) -> Occurrence | None:
    """The occurrence the rule puts on `original`, as it was changed."""
    if not occurs_on(task, original):
        return None
    change = (task.exceptions or {}).get(original.isoformat())
    if change is None:
        return Occurrence(original, original, task.start_time, task.est_minutes)
    if change.get("skip"):
        return Occurrence(original, original, task.start_time, task.est_minutes, skipped=True)
    at, minutes = change.get("start_time"), change.get("est_minutes")
    return Occurrence(
        original,
        date.fromisoformat(change["day"]),
        time.fromisoformat(at) if at else None,
        task.est_minutes if minutes is None else minutes,
    )


def occurrences_on(task: Task, day: date) -> list[Occurrence]:
    """A recurring task's occurrences on `day`: the rule's own unless it was moved away or
    skipped, then any moved here, by original day."""
    own = occurrence_of(task, day)
    found = [own] if own and own.day == day and not own.skipped else []
    for key in sorted(task.exceptions or {}):
        if key == day.isoformat() or (task.exceptions or {})[key].get("day") != day.isoformat():
            continue
        if moved := occurrence_of(task, date.fromisoformat(key)):
            found.append(moved)
    return found


def check_exceptions(
    exceptions: Mapping[str, DayChange] | None, rule: str | None
) -> dict[str, Any] | None:
    """As stored: null without a repeat rule or with nothing in it."""
    if not exceptions or rule is None:
        return None
    return {day: change.model_dump() for day, change in sorted(exceptions.items())}


def check_schedule(
    due_date: date | None, starts_on: date | None, rule: str | None
) -> tuple[date | None, date | None, str | None]:
    """Return (due_date, starts_on, rrule) normalised, or raise Invalid (D-029)."""
    if rule is None:
        if starts_on is not None:
            raise Invalid("starts_on is for repeating tasks; one-off tasks use due_date.")
        return due_date, None, None
    if starts_on is None:
        raise Invalid("A repeating task needs starts_on, its first day.")
    if due_date is not None:
        raise Invalid("A repeating task has no due_date; it appears on each day it repeats.")
    parse_rrule(rule, starts_on)
    return None, starts_on, normalise_rrule(rule)


def check_start_time(
    start_time: time | None, due_date: date | None, rule: str | None
) -> time | None:
    """Return the time of day to the minute, or raise Invalid (D-098g)."""
    if start_time is None:
        return None
    if start_time.tzinfo is not None:
        raise Invalid("A task's time is a time of day, without a time zone.")
    if due_date is None and rule is None:
        raise Invalid("A task needs a day before it can have a time.")
    return start_time.replace(second=0, microsecond=0)


async def _check_links(
    session: AsyncSession, area_id: uuid.UUID | None, goal_id: uuid.UUID | None
) -> None:
    if area_id is not None:
        area = await session.get(Area, area_id)
        if area is None or area.deleted_at is not None:
            raise Invalid(f"Area {area_id} doesn't exist.")
    if goal_id is not None:
        goal = await session.get(Node, goal_id)
        if goal is None or goal.deleted_at is not None or goal.type != "goal":
            raise Invalid(f"Goal {goal_id} doesn't exist.")


# ---------------------------------------------------------------- task_done events


async def check_task_done(
    session: AsyncSession, task_id: uuid.UUID | None, payload: dict[str, Any]
) -> dict[str, Any]:
    """Validate a task_done event's task and payload; return the payload to store.

    Shared by POST /tasks/{id}/complete, POST /events and sync.
    """
    if task_id is None:
        raise Invalid("A task_done event needs a task_id.")
    task = await session.get(Task, task_id)
    if task is None or task.deleted_at is not None:
        raise Invalid(f"Task {task_id} doesn't exist.")
    raw = payload.get("occurrence_date")
    if task.rrule is None:
        if raw is not None:
            raise Invalid("occurrence_date is only for repeating tasks.")
        return dict(payload)
    if raw is None:
        raise Invalid("Completing a repeating task needs the occurrence_date it was done for.")
    try:
        day = date.fromisoformat(str(raw))
    except ValueError as exc:
        raise Invalid("occurrence_date must be a date like 2026-10-21.") from exc
    if not occurs_on(task, day):
        raise Invalid(f"“{task.title}” doesn't repeat on {day.isoformat()}.")
    return dict(payload) | {"occurrence_date": day.isoformat()}


async def _done_occurrences(
    session: AsyncSession, task_ids: Sequence[uuid.UUID], days: Sequence[date]
) -> set[tuple[uuid.UUID, date]]:
    """The (task, original day) pairs that are done."""
    if not task_ids:
        return set()
    named = Event.payload["occurrence_date"].astext
    rows = await session.execute(
        select(Event.task_id, named).where(
            Event.kind == "task_done",
            Event.deleted_at.is_(None),
            Event.task_id.in_(task_ids),
            named.in_({day.isoformat() for day in days}),
        )
    )
    return {(task_id, date.fromisoformat(day)) for task_id, day in rows if task_id is not None}


# ---------------------------------------------------------------- CRUD


async def list_tasks(
    session: AsyncSession, *, status: str | None = None, area_id: uuid.UUID | None = None
) -> Sequence[Task]:
    query = select(Task).where(Task.deleted_at.is_(None))
    if status is not None:
        query = query.where(Task.status == status)
    if area_id is not None:
        query = query.where(Task.area_id == area_id)
    return (await session.scalars(query.order_by(Task.created_at))).all()


async def get_task(session: AsyncSession, task_id: uuid.UUID) -> Task:
    return await get_live(session, Task, task_id)


async def create_task(session: AsyncSession, body: TaskCreate) -> Task:
    await _check_links(session, body.area_id, body.goal_id)
    due_date, starts_on, rule = check_schedule(body.due_date, body.starts_on, body.rrule)
    start_time = check_start_time(body.start_time, due_date, rule)
    task = Task(
        **stamps(body),
        title=body.title,
        notes=body.notes,
        area_id=body.area_id,
        goal_id=body.goal_id,
        due_date=due_date,
        starts_on=starts_on,
        rrule=rule,
        est_minutes=body.est_minutes,
        start_time=start_time,
        exceptions=check_exceptions(body.exceptions, rule),
        status="open",
    )
    await insert(session, task)
    return task


async def update_task(session: AsyncSession, task_id: uuid.UUID, patch: TaskPatch) -> Task:
    task = await get_live(session, Task, task_id)
    changes = patch.changes()
    await _check_links(session, changes.get("area_id"), changes.get("goal_id"))
    if {"due_date", "starts_on", "rrule"} & changes.keys():
        merged = {
            "due_date": task.due_date,
            "starts_on": task.starts_on,
            "rrule": task.rrule,
        } | {k: v for k, v in changes.items() if k in ("due_date", "starts_on", "rrule")}
        due_date, starts_on, rule = check_schedule(
            merged["due_date"], merged["starts_on"], merged["rrule"]
        )
        changes |= {"due_date": due_date, "starts_on": starts_on, "rrule": rule}
    if {"due_date", "starts_on", "rrule", "start_time"} & changes.keys():
        changes["start_time"] = check_start_time(
            changes.get("start_time", task.start_time),
            changes.get("due_date", task.due_date),
            changes.get("rrule", task.rrule),
        )
    if "exceptions" in changes:
        changes["exceptions"] = check_exceptions(patch.exceptions, changes.get("rrule", task.rrule))
    elif changes.get("rrule", task.rrule) is None:
        changes["exceptions"] = None
    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = patch.updated_at or now()
    await session.flush()
    return task


async def delete_task(session: AsyncSession, task_id: uuid.UUID) -> None:
    await tombstone(session, Task, task_id)


async def complete_task(session: AsyncSession, task_id: uuid.UUID, body: TaskComplete) -> Event:
    """Write a task_done event; a one-off task also becomes `done`."""
    task = await get_live(session, Task, task_id)
    if task.status != "open":
        raise Conflict(f"“{task.title}” isn't open (it's {task.status}).")
    payload: dict[str, Any] = {}
    if body.occurrence_date is not None:
        payload["occurrence_date"] = body.occurrence_date.isoformat()
    payload = await check_task_done(session, task.id, payload)
    if task.rrule is not None:
        day = date.fromisoformat(payload["occurrence_date"])
        if await _done_occurrences(session, [task.id], [day]):
            raise Conflict(f"“{task.title}” is already done for {day.isoformat()}.")

    event_stamps = stamps(body)
    event = Event(
        **event_stamps,
        ts=body.ts or event_stamps["created_at"],
        kind="task_done",
        task_id=task.id,
        payload=payload,
    )
    await insert(session, event)
    if task.rrule is None:
        task.status = "done"
        task.updated_at = event_stamps["created_at"]
        await session.flush()
    return event


# ---------------------------------------------------------------- Today


async def tasks_for_day(
    session: AsyncSession, day: date
) -> tuple[list[tuple[Task, Occurrence | None, bool]], list[Task]]:
    """(today, still_open). Today holds (task, occurrence, done) in creation order."""
    live = select(Task).where(Task.deleted_at.is_(None)).order_by(Task.created_at)

    one_off_today = await session.scalars(
        live.where(Task.rrule.is_(None), Task.due_date == day, Task.status != "archived")
    )
    recurring = await session.scalars(live.where(Task.rrule.is_not(None), Task.status == "open"))
    occurring = [(task, found) for task in recurring for found in occurrences_on(task, day)]
    done = await _done_occurrences(
        session, [task.id for task, _ in occurring], [found.original for _, found in occurring]
    )

    today: list[tuple[Task, Occurrence | None, bool]] = [
        (task, None, task.status == "done") for task in one_off_today
    ]
    today += [(task, found, (task.id, found.original) in done) for task, found in occurring]
    today.sort(key=lambda item: item[0].created_at)

    still_open = (
        await session.scalars(
            select(Task)
            .where(
                Task.deleted_at.is_(None),
                Task.rrule.is_(None),
                Task.status == "open",
                Task.due_date < day,
            )
            .order_by(Task.due_date, Task.created_at)
        )
    ).all()
    return today, list(still_open)
