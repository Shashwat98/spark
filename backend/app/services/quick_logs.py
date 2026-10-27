"""Quick-log mapping (P2-21, DATA_MODEL "Events", D-087).

A quick log is saved as typed, on the device. When it syncs, the `map_quick_log` job reads
it into at most three values for the person's own metrics, and they're written here as
**proposed** `metric_log` events: `payload.status = 'proposed'`,
`payload.source_quick_log = <the quick log's id>`, at the quick log's time. They sync to
the phone and show as a suggestion card on Today; one tap confirms (`status: confirmed`),
"Not quite" tombstones it. Nothing is ever applied on its own, and proposed logs stay out
of history, export and stats until confirmed (D-055, D-056).

The metrics: the quick log's tracker's when one was picked (`payload.tracker_id`), else
every live one. Each value is checked against its metric's type exactly as a log is
(`events.check_value`), so the model can't write anything a log couldn't hold.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, Metric, Tracker
from app.services.errors import Invalid
from app.services.events import check_value

NAMESPACE = uuid.UUID("3c8b5e72-1f4a-4d96-b0e3-7a2c9d15f648")
LAPTOP = "laptop"
TYPE_WORDS = {
    "boolean": "yes/no",
    "number": "number",
    "scale": "1–5 scale",
    "duration": "duration in minutes",
    "choice": "choice",
    "text": "text",
}


def proposal_id(quick_log_id: uuid.UUID, metric_id: uuid.UUID) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{quick_log_id}/{metric_id}")


@dataclass(frozen=True)
class Choice:
    metric: Metric
    tracker: Tracker


async def metrics_for(session: AsyncSession, quick_log: Event) -> list[Choice]:
    """The live metrics a quick log may map to, in the person's order."""
    query = (
        select(Metric, Tracker)
        .join(Tracker, Tracker.id == Metric.tracker_id)
        .where(
            Metric.deleted_at.is_(None),
            Metric.archived_at.is_(None),
            Tracker.deleted_at.is_(None),
            Tracker.archived_at.is_(None),
        )
        .order_by(Tracker.sort_order.nulls_last(), Tracker.name, Metric.sort_order.nulls_last())
    )
    tracker_id = (quick_log.payload or {}).get("tracker_id")
    if tracker_id:
        query = query.where(Tracker.id == uuid.UUID(str(tracker_id)))
    return [Choice(m, t) for m, t in (await session.execute(query)).all()]


def describe(choice: Choice) -> str:
    metric = choice.metric
    words = TYPE_WORDS.get(metric.type, metric.type)
    if metric.type == "number" and metric.unit:
        words += f" ({metric.unit})"
    if metric.type == "choice":
        words += ": " + ", ".join((metric.options or {}).get("choices", []))
    name = (
        metric.name
        if metric.name == choice.tracker.name
        else f"{choice.tracker.name} · {metric.name}"
    )
    return f"{name} [{words}]"


def as_log_value(metric: Metric, value: Any) -> tuple[float | None, str | None]:
    """The model's value as a log of this metric holds it, or raise Invalid."""
    if metric.type in ("choice", "text"):
        return check_value(metric, None, str(value) if value is not None else None)
    if isinstance(value, bool):
        number: float = 1.0 if value else 0.0
    elif isinstance(value, int | float):
        number = float(value)
    else:
        raise Invalid(f"{metric.name} takes a number, not {value!r}.")
    if metric.type == "boolean" and number not in (0, 1):
        raise Invalid(f"{metric.name} is yes or no: true or false.")
    if metric.type == "duration":
        number = round(number * 60)  # minutes in, seconds stored
    return check_value(metric, number, None)


async def already_mapped(session: AsyncSession, quick_log_id: uuid.UUID) -> bool:
    """Has this quick log been read already (any proposal from it, even one dismissed)?"""
    found = await session.scalar(
        select(Event.id)
        .where(
            Event.kind == "metric_log",
            Event.payload["source_quick_log"].astext == str(quick_log_id),
        )
        .limit(1)
    )
    return found is not None


@dataclass(frozen=True)
class Proposed:
    metric: Metric
    value_num: float | None
    value_text: str | None


async def propose(
    session: AsyncSession, quick_log: Event, proposals: Sequence[Proposed]
) -> list[uuid.UUID]:
    """Write the proposed logs, at the quick log's time. Returns their ids."""
    now = datetime.now(UTC)
    ids = []
    for proposed in proposals:
        event_id = proposal_id(quick_log.id, proposed.metric.id)
        if await session.get(Event, event_id) is not None:
            continue
        session.add(
            Event(
                id=event_id,
                created_at=now,
                updated_at=now,
                origin_device=LAPTOP,
                ts=quick_log.ts,
                kind="metric_log",
                metric_id=proposed.metric.id,
                value_num=proposed.value_num,
                value_text=proposed.value_text,
                payload={"status": "proposed", "source_quick_log": str(quick_log.id)},
            )
        )
        ids.append(event_id)
    await session.flush()
    return ids
