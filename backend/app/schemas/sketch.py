"""API schemas for Spark's tracker sketch (P2-22, D-088): the sketch in the shape the
tracking tables hold (cadence days, options and targets as stored; durations in seconds)."""

import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, StringConstraints

from app.models import Job
from app.schemas.jobs import JobStatus

MetricKind = Literal["number", "duration", "scale", "boolean", "choice", "text"]
CadenceKind = Literal["daily", "weekly", "days", "whenever"]


class SketchMetric(BaseModel):
    name: str
    type: MetricKind
    unit: str | None = None
    options: dict[str, Any] | None = None
    target: dict[str, Any] | None = None


class SketchTracker(BaseModel):
    name: str
    cadence: CadenceKind
    cadence_days: list[int] | None = None
    metrics: list[SketchMetric]


class SketchArea(BaseModel):
    name: str
    area_id: uuid.UUID | None = None  # an existing area of the same name, reused
    trackers: list[SketchTracker]


class Sketch(BaseModel):
    areas: list[SketchArea]


class SketchIn(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]


class SketchJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    sketch: Sketch | None = None  # once done
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "SketchJobOut":
        out = job.output or {}
        return cls(
            job_id=job.id,
            status=job.status,
            sketch=out.get("sketch") if job.status == "done" else None,
            error=job.error if job.status in ("failed", "parked") else None,
        )
