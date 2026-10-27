"""Areas, trackers and metrics (P1-04). Thin: validation and rules live in app.services."""

import uuid
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Area, Metric, Tracker
from app.schemas.sketch import SketchIn, SketchJobOut
from app.schemas.tracking import (
    AreaCreate,
    AreaOut,
    AreaPatch,
    MetricCreate,
    MetricNewVersion,
    MetricOut,
    MetricPatch,
    TrackerCreate,
    TrackerOut,
    TrackerPatch,
)
from app.services import asking, tracking

Session = Annotated[AsyncSession, Depends(get_session)]

areas = APIRouter(prefix="/areas", tags=["tracking"])
trackers = APIRouter(prefix="/trackers", tags=["tracking"])
metrics = APIRouter(prefix="/metrics", tags=["tracking"])


# ---------------------------------------------------------------- areas


@areas.get("", response_model=list[AreaOut])
async def list_areas(session: Session, include_archived: bool = False) -> Sequence[Area]:
    return await tracking.list_areas(session, include_archived)


@areas.post("", response_model=AreaOut, status_code=status.HTTP_201_CREATED)
async def create_area(body: AreaCreate, session: Session) -> Area:
    area = await tracking.create_area(session, body)
    await session.commit()
    return area


@areas.get("/{area_id}", response_model=AreaOut)
async def get_area(area_id: uuid.UUID, session: Session) -> Area:
    return await tracking.get_area(session, area_id)


@areas.patch("/{area_id}", response_model=AreaOut)
async def update_area(area_id: uuid.UUID, patch: AreaPatch, session: Session) -> Area:
    area = await tracking.update_area(session, area_id, patch)
    await session.commit()
    return area


@areas.delete("/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_area(area_id: uuid.UUID, session: Session) -> Response:
    """Tombstone (deleted_at); rows are never hard-deleted while sync exists."""
    await tracking.delete_area(session, area_id)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- trackers


@trackers.get("", response_model=list[TrackerOut])
async def list_trackers(
    session: Session, area_id: uuid.UUID | None = None, include_archived: bool = False
) -> Sequence[Tracker]:
    return await tracking.list_trackers(session, area_id, include_archived)


@trackers.post("", response_model=TrackerOut, status_code=status.HTTP_201_CREATED)
async def create_tracker(body: TrackerCreate, session: Session) -> Tracker:
    tracker = await tracking.create_tracker(session, body)
    await session.commit()
    return tracker


@trackers.post("/propose", status_code=status.HTTP_202_ACCEPTED)
async def propose_trackers(body: SketchIn, session: Session) -> SketchJobOut:
    """Spark's sketch from a sentence (P2-22, D-088): an interactive job the app polls.
    Nothing is written to the tracking tables; the device keeps the sketch until Keep."""
    job = await asking.start(session, "sketch_trackers", {"text": body.text})
    await session.commit()
    return SketchJobOut.from_job(job)


@trackers.get("/propose/{job_id}")
async def read_sketch(job_id: uuid.UUID, session: Session) -> SketchJobOut:
    return SketchJobOut.from_job(await asking.job_of(session, job_id, "sketch_trackers"))


@trackers.get("/{tracker_id}", response_model=TrackerOut)
async def get_tracker(tracker_id: uuid.UUID, session: Session) -> Tracker:
    return await tracking.get_tracker(session, tracker_id)


@trackers.patch("/{tracker_id}", response_model=TrackerOut)
async def update_tracker(tracker_id: uuid.UUID, patch: TrackerPatch, session: Session) -> Tracker:
    tracker = await tracking.update_tracker(session, tracker_id, patch)
    await session.commit()
    return tracker


@trackers.delete("/{tracker_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tracker(tracker_id: uuid.UUID, session: Session) -> Response:
    """Tombstone. The app archives trackers instead (SCREENS §7.4); this is for sync parity."""
    await tracking.delete_tracker(session, tracker_id)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- metrics (no DELETE: D-005)


@metrics.get("", response_model=list[MetricOut])
async def list_metrics(
    session: Session, tracker_id: uuid.UUID | None = None, include_archived: bool = False
) -> Sequence[Metric]:
    return await tracking.list_metrics(session, tracker_id, include_archived)


@metrics.post("", response_model=MetricOut, status_code=status.HTTP_201_CREATED)
async def create_metric(body: MetricCreate, session: Session) -> Metric:
    metric = await tracking.create_metric(session, body)
    await session.commit()
    return metric


@metrics.get("/{metric_id}", response_model=MetricOut)
async def get_metric(metric_id: uuid.UUID, session: Session) -> Metric:
    return await tracking.get_metric(session, metric_id)


@metrics.patch("/{metric_id}", response_model=MetricOut)
async def update_metric(metric_id: uuid.UUID, patch: MetricPatch, session: Session) -> Metric:
    """Rename, re-unit, change options or target, reorder, archive. Never the type (409)."""
    metric = await tracking.update_metric(session, metric_id, patch)
    await session.commit()
    return metric


@metrics.post(
    "/{metric_id}/new-version", response_model=MetricOut, status_code=status.HTTP_201_CREATED
)
async def new_metric_version(
    metric_id: uuid.UUID, body: MetricNewVersion, session: Session
) -> Metric:
    """Archive this metric and create its successor; the way to change a metric's type."""
    metric = await tracking.new_metric_version(session, metric_id, body)
    await session.commit()
    return metric


@metrics.get("/{metric_id}/versions", response_model=list[MetricOut])
async def metric_versions(metric_id: uuid.UUID, session: Session) -> list[Metric]:
    """Every version in this metric's chain, oldest first."""
    return await tracking.metric_versions(session, metric_id)
