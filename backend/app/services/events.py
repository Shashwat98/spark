"""Events: metric logs and quick logs (P1-05).

`check_event` holds the rules, so the REST API and sync (P1-08) accept exactly the same
rows. Services flush but never commit.
"""

import math
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, Metric, Node, Tracker
from app.schemas.events import EventCreate
from app.services.errors import Conflict, Invalid, NotFound
from app.services.tasks import check_task_done

MAX_TEXT_LENGTH = 5000

# Kinds accepted so far. task_skipped has no screen yet; the rest belong to later tickets.
# distill_requested: "Distill" on a journal entry, answered by the laptop (P2-20, D-023).
PLAN_KINDS = {"plan_committed", "plan_adjusted"}  # a goal plan started or changed (P3-02)
ACCEPTED_KINDS = {"metric_log", "quick_log", "task_done", "distill_requested"} | PLAN_KINDS


async def _live_metric(session: AsyncSession, metric_id: uuid.UUID) -> Metric:
    metric = await session.get(Metric, metric_id)
    # Archived metrics still take logs: a phone may log against a version that was
    # superseded while it was offline. Deleted ones don't.
    if metric is None or metric.deleted_at is not None:
        raise Invalid(f"Metric {metric_id} doesn't exist.")
    return metric


def check_value(
    metric: Metric, value_num: float | None, value_text: str | None
) -> tuple[float | None, str | None]:
    """Return (value_num, value_text) for a log of this metric, or raise Invalid."""
    name = metric.name
    if metric.type in ("choice", "text"):
        if value_num is not None:
            raise Invalid(f"{name} takes text, not a number.")
        text = (value_text or "").strip()
        if not text:
            raise Invalid(f"{name} needs a value.")
        if len(text) > MAX_TEXT_LENGTH:
            raise Invalid(f"{name} is limited to {MAX_TEXT_LENGTH} characters.")
        if metric.type == "choice":
            choices = (metric.options or {}).get("choices", [])
            if text not in choices:
                raise Invalid(f"{name} is one of: {', '.join(choices)}. Got “{text}”.")
        return None, text

    if value_text is not None:
        raise Invalid(f"{name} takes a number, not text.")
    if value_num is None:
        raise Invalid(f"{name} needs a value.")
    if not math.isfinite(value_num):
        raise Invalid(f"{name} needs a real number.")
    if metric.type == "boolean" and value_num not in (0, 1):
        raise Invalid(f"{name} is yes or no: send 1 or 0.")
    if metric.type == "scale" and value_num not in (1, 2, 3, 4, 5):
        raise Invalid(f"{name} is a 1–5 scale; got {value_num:g}.")
    if metric.type == "duration" and value_num < 0:
        raise Invalid(f"{name} is a duration in seconds and can't be negative.")
    return value_num, None


async def _plan_event(session: AsyncSession, body: EventCreate) -> dict[str, Any]:
    """A goal plan started (`plan_committed`) or changed (`plan_adjusted`): its goal node and
    the plan version, nothing else (P3-02, D-100)."""
    if body.node_id is None:
        raise Invalid(f"A {body.kind} event needs its goal's node_id.")
    if body.metric_id or body.task_id or body.value_num is not None or body.value_text:
        raise Invalid(f"A {body.kind} event takes a goal and a plan version, nothing else.")
    version = body.payload.get("plan_version")
    if set(body.payload) != {"plan_version"} or type(version) is not int or version < 1:
        raise Invalid(f"A {body.kind} event's payload is {{plan_version}}, a whole number ≥ 1.")
    goal = await session.get(Node, body.node_id)  # it exists; deleted since is fine (sync)
    if goal is None or goal.type != "goal":
        raise Invalid(f"Node {body.node_id} isn't a goal.")
    created = body.created_at or datetime.now(UTC)
    return {
        "id": body.id,
        "created_at": created,
        "updated_at": body.updated_at or created,
        "origin_device": body.origin_device,
        "ts": body.ts or created,
        "kind": body.kind,
        "node_id": body.node_id,
        "metric_id": None,
        "task_id": None,
        "value_num": None,
        "value_text": None,
        "payload": {"plan_version": version},
    }


async def _distill_request(session: AsyncSession, body: EventCreate) -> dict[str, Any]:
    """A request to distill a journal entry: its node and nothing else."""
    if body.node_id is None:
        raise Invalid("A distill request needs the journal entry's node_id.")
    if body.metric_id or body.task_id or body.value_num is not None or body.value_text:
        raise Invalid("A distill request takes a node_id and nothing else.")
    entry = await session.get(Node, body.node_id)  # it exists; deleted since is fine (sync)
    if entry is None or entry.type != "journal_entry":
        raise Invalid(f"Node {body.node_id} isn't a journal entry.")
    created = body.created_at or datetime.now(UTC)
    return {
        "id": body.id,
        "created_at": created,
        "updated_at": body.updated_at or created,
        "origin_device": body.origin_device,
        "ts": body.ts or created,
        "kind": body.kind,
        "node_id": body.node_id,
        "metric_id": None,
        "task_id": None,
        "value_num": None,
        "value_text": None,
        "payload": {},
    }


async def check_event(session: AsyncSession, body: EventCreate) -> dict[str, Any]:
    """Validate an event and return the column values to store, or raise Invalid."""
    if body.kind not in ACCEPTED_KINDS:
        raise Invalid(f"Events of kind {body.kind} aren't accepted yet.")
    if body.kind == "distill_requested":
        return await _distill_request(session, body)
    if body.kind in PLAN_KINDS:
        return await _plan_event(session, body)
    if body.node_id is not None:
        raise Invalid(f"A {body.kind} event doesn't link to a node.")
    if body.task_id is not None and body.kind != "task_done":
        raise Invalid(f"A {body.kind} event doesn't link to a task.")

    payload = dict(body.payload)
    if body.kind == "task_done":
        if body.metric_id is not None or body.value_num is not None or body.value_text:
            raise Invalid("A task_done event takes a task_id and nothing else.")
        payload = await check_task_done(session, body.task_id, payload)
        value_num, value_text = None, None
    elif body.kind == "metric_log":
        if body.metric_id is None:
            raise Invalid("A metric log needs a metric_id.")
        metric = await _live_metric(session, body.metric_id)
        value_num, value_text = check_value(metric, body.value_num, body.value_text)
    else:  # quick_log: raw text, saved as typed; mapped onto metrics later (Phase 2)
        if body.metric_id is not None or body.value_num is not None:
            raise Invalid("A quick log is just text; it doesn't take a metric or a number.")
        value_text = (body.value_text or "").strip()
        if not value_text:
            raise Invalid("A quick log needs some text.")
        if len(value_text) > MAX_TEXT_LENGTH:
            raise Invalid(f"A quick log is limited to {MAX_TEXT_LENGTH} characters.")
        value_num = None
        if "tracker_id" in payload:  # attached to a tracker in the capture sheet (D-028)
            try:
                tracker_id = uuid.UUID(str(payload["tracker_id"]))
            except ValueError as exc:
                raise Invalid("payload.tracker_id must be a tracker id.") from exc
            tracker = await session.get(Tracker, tracker_id)
            if tracker is None or tracker.deleted_at is not None:
                raise Invalid(f"Tracker {tracker_id} doesn't exist.")
            payload["tracker_id"] = str(tracker_id)

    created = body.created_at or datetime.now(UTC)
    return {
        "id": body.id,
        "created_at": created,
        "updated_at": body.updated_at or created,
        "origin_device": body.origin_device,
        "ts": body.ts or created,
        "kind": body.kind,
        "metric_id": body.metric_id,
        "task_id": body.task_id,
        "value_num": value_num,
        "value_text": value_text,
        "payload": payload,
    }


async def create_event(session: AsyncSession, body: EventCreate) -> Event:
    if await session.get(Event, body.id) is not None:
        raise Conflict(f"An event with id {body.id} already exists.")
    event = Event(**await check_event(session, body))
    session.add(event)
    await session.flush()
    return event


async def get_event(session: AsyncSession, event_id: uuid.UUID) -> Event:
    event = await session.get(Event, event_id)
    if event is None or event.deleted_at is not None:
        raise NotFound(f"Event {event_id} doesn't exist.")
    return event


async def list_events(
    session: AsyncSession,
    *,
    metric_id: uuid.UUID | None = None,
    kind: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = 1000,
) -> Sequence[Event]:
    """Live events, oldest first. `start` is inclusive and `end` exclusive, on `ts`."""
    query = select(Event).where(Event.deleted_at.is_(None))
    if metric_id is not None:
        query = query.where(Event.metric_id == metric_id)
    if kind is not None:
        query = query.where(Event.kind == kind)
    if start is not None:
        query = query.where(Event.ts >= start)
    if end is not None:
        query = query.where(Event.ts < end)
    query = query.order_by(Event.ts, Event.created_at).limit(limit)
    return (await session.scalars(query)).all()
