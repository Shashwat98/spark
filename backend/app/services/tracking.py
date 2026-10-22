"""Areas → trackers → metrics: domain logic for the tracking structure (P1-04).

Services take a session and plain values, flush but never commit (the caller owns the
transaction), and raise app.services.errors on bad input.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Area, Metric, SyncableMixin, Tracker
from app.schemas.tracking import (
    AreaCreate,
    AreaPatch,
    MetricCreate,
    MetricNewVersion,
    MetricPatch,
    SyncableCreate,
    TrackerCreate,
    TrackerPatch,
)
from app.services.errors import Conflict, Invalid, NotFound
from app.services.tracking_rules import check_cadence, check_metric_config


def _now() -> datetime:
    return datetime.now(UTC)


class Stamps(TypedDict):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    origin_device: str


def _stamps(body: SyncableCreate) -> Stamps:
    created = body.created_at or _now()
    return {
        "id": body.id,
        "created_at": created,
        "updated_at": body.updated_at or created,
        "origin_device": body.origin_device,
    }


async def _get_live[Row: (Area, Tracker, Metric)](
    session: AsyncSession, model: type[Row], row_id: uuid.UUID
) -> Row:
    row = await session.get(model, row_id)
    if row is None or row.deleted_at is not None:
        raise NotFound(f"{model.__name__} {row_id} doesn't exist.")
    return row


async def _insert(session: AsyncSession, row: SyncableMixin) -> None:
    if await session.get(type(row), row.id) is not None:
        raise Conflict(f"A {type(row).__name__.lower()} with id {row.id} already exists.")
    session.add(row)
    await session.flush()


async def _list[Row: (Area, Tracker, Metric)](
    session: AsyncSession,
    model: type[Row],
    include_archived: bool,
    *filters: object,
) -> Sequence[Row]:
    query = select(model).where(model.deleted_at.is_(None), *filters)  # type: ignore[arg-type]
    if not include_archived:
        query = query.where(model.archived_at.is_(None))
    query = query.order_by(model.sort_order.asc().nulls_last(), model.created_at)
    return (await session.scalars(query)).all()


async def _tombstone[Row: (Area, Tracker, Metric)](
    session: AsyncSession, model: type[Row], row_id: uuid.UUID
) -> None:
    row = await _get_live(session, model, row_id)
    row.deleted_at = row.updated_at = _now()
    await session.flush()


# ---------------------------------------------------------------- areas


async def list_areas(session: AsyncSession, include_archived: bool = False) -> Sequence[Area]:
    return await _list(session, Area, include_archived)


async def get_area(session: AsyncSession, area_id: uuid.UUID) -> Area:
    return await _get_live(session, Area, area_id)


async def create_area(session: AsyncSession, body: AreaCreate) -> Area:
    area = Area(
        **_stamps(body),
        name=body.name,
        colour=body.colour,
        icon=body.icon,
        gamified=body.gamified,
        sort_order=body.sort_order,
    )
    await _insert(session, area)
    return area


async def update_area(session: AsyncSession, area_id: uuid.UUID, patch: AreaPatch) -> Area:
    area = await _get_live(session, Area, area_id)
    for field, value in patch.changes().items():
        setattr(area, field, value)
    area.updated_at = patch.updated_at or _now()
    await session.flush()
    return area


async def delete_area(session: AsyncSession, area_id: uuid.UUID) -> None:
    await _tombstone(session, Area, area_id)


# ---------------------------------------------------------------- trackers


async def list_trackers(
    session: AsyncSession, area_id: uuid.UUID | None = None, include_archived: bool = False
) -> Sequence[Tracker]:
    filters = [] if area_id is None else [Tracker.area_id == area_id]
    return await _list(session, Tracker, include_archived, *filters)


async def get_tracker(session: AsyncSession, tracker_id: uuid.UUID) -> Tracker:
    return await _get_live(session, Tracker, tracker_id)


async def _require_area(session: AsyncSession, area_id: uuid.UUID) -> None:
    try:
        await _get_live(session, Area, area_id)
    except NotFound as exc:
        raise Invalid(f"Area {area_id} doesn't exist.") from exc


async def create_tracker(session: AsyncSession, body: TrackerCreate) -> Tracker:
    await _require_area(session, body.area_id)
    tracker = Tracker(
        **_stamps(body),
        area_id=body.area_id,
        name=body.name,
        description=body.description,
        cadence=body.cadence,
        cadence_days=check_cadence(body.cadence, body.cadence_days),
        sort_order=body.sort_order,
    )
    await _insert(session, tracker)
    return tracker


async def update_tracker(
    session: AsyncSession, tracker_id: uuid.UUID, patch: TrackerPatch
) -> Tracker:
    tracker = await _get_live(session, Tracker, tracker_id)
    changes = patch.changes()
    if "area_id" in changes:
        await _require_area(session, changes["area_id"])
    if "cadence" in changes or "cadence_days" in changes:
        cadence = changes.get("cadence", tracker.cadence)
        # Switching to daily/whenever without sending days clears them.
        days = changes.get(
            "cadence_days", None if cadence in ("daily", "whenever") else tracker.cadence_days
        )
        changes["cadence_days"] = check_cadence(cadence, days)
    for field, value in changes.items():
        setattr(tracker, field, value)
    tracker.updated_at = patch.updated_at or _now()
    await session.flush()
    return tracker


async def delete_tracker(session: AsyncSession, tracker_id: uuid.UUID) -> None:
    await _tombstone(session, Tracker, tracker_id)


# ---------------------------------------------------------------- metrics


async def list_metrics(
    session: AsyncSession, tracker_id: uuid.UUID | None = None, include_archived: bool = False
) -> Sequence[Metric]:
    filters = [] if tracker_id is None else [Metric.tracker_id == tracker_id]
    return await _list(session, Metric, include_archived, *filters)


async def get_metric(session: AsyncSession, metric_id: uuid.UUID) -> Metric:
    return await _get_live(session, Metric, metric_id)


async def create_metric(session: AsyncSession, body: MetricCreate) -> Metric:
    try:
        await _get_live(session, Tracker, body.tracker_id)
    except NotFound as exc:
        raise Invalid(f"Tracker {body.tracker_id} doesn't exist.") from exc
    unit, options, target = check_metric_config(body.type, body.unit, body.options, body.target)
    metric = Metric(
        **_stamps(body),
        tracker_id=body.tracker_id,
        name=body.name,
        type=body.type,
        unit=unit,
        options=options,
        target=target,
        version=1,
        sort_order=body.sort_order,
    )
    await _insert(session, metric)
    return metric


async def update_metric(session: AsyncSession, metric_id: uuid.UUID, patch: MetricPatch) -> Metric:
    metric = await _get_live(session, Metric, metric_id)
    changes = patch.changes()
    if changes.pop("type", metric.type) != metric.type:
        raise Conflict(
            "A metric's type can't change, so its history stays readable. "
            f"Create a new version instead: POST /api/metrics/{metric_id}/new-version."
        )
    if {"unit", "options", "target"} & changes.keys():
        unit, options, target = check_metric_config(
            metric.type,
            changes.get("unit", metric.unit),
            changes.get("options", metric.options),
            changes.get("target", metric.target),
        )
        changes |= {"unit": unit, "options": options, "target": target}
    for field, value in changes.items():
        setattr(metric, field, value)
    metric.updated_at = patch.updated_at or _now()
    await session.flush()
    return metric


async def new_metric_version(
    session: AsyncSession, metric_id: uuid.UUID, body: MetricNewVersion
) -> Metric:
    """Archive `metric_id` and create its successor (`supersedes`, `version + 1`)."""
    old = await _get_live(session, Metric, metric_id)
    newer = await session.scalar(
        select(Metric.id).where(Metric.supersedes == old.id, Metric.deleted_at.is_(None))
    )
    if newer is not None:
        raise Conflict(f"Metric {metric_id} already has a newer version ({newer}).")

    unit, options, target = check_metric_config(body.type, body.unit, body.options, body.target)
    stamps = _stamps(body)
    new = Metric(
        **stamps,
        tracker_id=old.tracker_id,
        name=body.name or old.name,
        type=body.type,
        unit=unit,
        options=options,
        target=target,
        version=old.version + 1,
        supersedes=old.id,
        sort_order=old.sort_order,
    )
    await _insert(session, new)
    old.archived_at = old.archived_at or stamps["created_at"]
    old.updated_at = stamps["created_at"]
    await session.flush()
    return new


async def metric_versions(session: AsyncSession, metric_id: uuid.UUID) -> list[Metric]:
    """The whole chain this metric belongs to, oldest first (charts follow it; DATA_MODEL)."""
    metric = await _get_live(session, Metric, metric_id)
    chain = [metric]
    while chain[0].supersedes is not None:
        older = await session.get(Metric, chain[0].supersedes)
        if older is None:
            break
        chain.insert(0, older)
    while True:
        newer = await session.scalar(
            select(Metric).where(Metric.supersedes == chain[-1].id, Metric.deleted_at.is_(None))
        )
        if newer is None:
            return chain
        chain.append(newer)
