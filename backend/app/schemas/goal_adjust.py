"""Weekly adjust (P3-09, D-107): `POST /goals/{id}/adjust-note`, `POST /goals/{id}/lighten`
and their polls. Both jobs write nothing; the device writes the plan's next version."""

import datetime as dt
import uuid
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import Job
from app.schemas.jobs import JobStatus
from app.services.tracking_rules import Target


class AdjustNoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    week_start: dt.date  # the Monday of the week looked back on


class NextOnce(BaseModel):
    """A one-off proposed for next week; `task_id` when it reuses an open task."""

    title: str
    minutes: int
    task_id: uuid.UUID | None = None


class AdjustNoteJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    goal_id: uuid.UUID | None = None
    skipped: str | None = None  # "gone", "not_started" or "finished"
    week_start: dt.date | None = None
    note: str | None = None
    next_week: list[NextOnce] = []
    planned_minutes: int | None = None
    done_minutes: int | None = None
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "AdjustNoteJobOut":
        out: dict[str, Any] = (job.output or {}) if job.status == "done" else {}
        return cls(
            job_id=job.id,
            status=job.status,
            goal_id=out.get("goal_id") or (job.input or {}).get("goal_id"),
            skipped=out.get("skipped"),
            week_start=out.get("week_start"),
            note=out.get("note"),
            next_week=out.get("next_week") or [],
            planned_minutes=out.get("planned_minutes"),
            done_minutes=out.get("done_minutes"),
            error=job.error if job.status in ("failed", "parked") else None,
        )


class LightenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    free_minutes: int = Field(ge=0, le=7 * 24 * 60)  # free for this goal next week


class FullShapeOut(BaseModel):
    est_minutes: int
    rrule: str | None = None
    target: Target | None = None


class LighterMeta(BaseModel):
    """The edits `adjust` takes for a target: its lighter shape and the full one it had."""

    est_minutes: int
    rrule: str | None = None
    target: Target | None = None
    full: FullShapeOut


class LighterTarget(BaseModel):
    id: uuid.UUID
    title: str
    metadata: LighterMeta


class LightenJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    goal_id: uuid.UUID | None = None
    skipped: Literal["gone", "not_started", "finished", "nothing_weekly"] | None = None
    free_minutes: int | None = None
    planned_minutes: int | None = None  # the plan's minutes a week now
    lighter_minutes: int | None = None  # after the lighter week
    summary: str | None = None
    targets: list[LighterTarget] = []
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "LightenJobOut":
        out: dict[str, Any] = (job.output or {}) if job.status == "done" else {}
        return cls(
            job_id=job.id,
            status=job.status,
            goal_id=out.get("goal_id") or (job.input or {}).get("goal_id"),
            skipped=out.get("skipped"),
            free_minutes=out.get("free_minutes"),
            planned_minutes=out.get("planned_minutes"),
            lighter_minutes=out.get("lighter_minutes"),
            summary=out.get("summary"),
            targets=out.get("targets") or [],
            error=job.error if job.status in ("failed", "parked") else None,
        )
