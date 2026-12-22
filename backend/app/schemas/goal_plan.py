"""A goal's plan proposal (P3-05, D-103): `POST /goals/{id}/plan` and its poll."""

import uuid
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import Job
from app.schemas.jobs import JobStatus


class PlanIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trim: bool = False  # Trim it: a lighter version of the current proposal, edits included
    # "Change" (P3-06, D-104): what the person would like changed, in their words.
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None


class PlanJobOut(BaseModel):
    """The job; when done, the proposal's numbers. The nodes themselves arrive by sync."""

    job_id: uuid.UUID
    status: JobStatus
    goal_id: uuid.UUID | None = None
    skipped: str | None = None  # "started", "draft" or "gone": nothing was proposed
    planned_minutes: int | None = None
    weekly_minutes: int | None = None
    over_budget: bool = False
    trimmed: bool = False  # trimmed once automatically before it was shown (D-095)
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "PlanJobOut":
        out: dict[str, Any] = (job.output or {}) if job.status == "done" else {}
        return cls(
            job_id=job.id,
            status=job.status,
            goal_id=out.get("goal_id") or (job.input or {}).get("goal_id"),
            skipped=out.get("skipped"),
            planned_minutes=out.get("planned_minutes"),
            weekly_minutes=out.get("weekly_minutes"),
            over_budget=bool(out.get("over_budget")),
            trimmed=bool(out.get("trimmed")),
            error=job.error if job.status in ("failed", "parked") else None,
        )
