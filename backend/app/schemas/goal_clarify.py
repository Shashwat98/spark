"""The goal conversation (P3-04, D-102): `POST /goals/clarify` and its poll."""

import uuid
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import Job
from app.schemas.goals import MAX_QUESTIONS, ClarifyAsks, ClarifyTurn
from app.schemas.jobs import JobStatus


class ClarifyIn(BaseModel):
    """The draft goal and its conversation so far, every question answered ("" skipped)."""

    model_config = ConfigDict(extra="forbid")

    goal_id: uuid.UUID
    turns: Annotated[list[ClarifyTurn], Field(max_length=MAX_QUESTIONS)] = []

    @model_validator(mode="after")
    def _answered(self) -> "ClarifyIn":
        if any(t.answer is None for t in self.turns):
            raise ValueError("answer every question before asking for the next ('' skips one)")
        return self


class NextTurn(BaseModel):
    question: str  # grows while `partial`
    asks: ClarifyAsks | None = None
    replies: list[str] = []


class KnownSoFar(BaseModel):
    outcome: str | None = None
    why: str | None = None
    weeks: int | None = None
    weekly_minutes: int | None = None
    week_minutes: int | None = None  # the hours a week for all goals, when it was asked
    area_id: uuid.UUID | None = None


class ClarifyJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    partial: bool = True
    done: bool = False  # the conversation has what it needs (or used its 6 questions)
    turn: NextTurn | None = None  # the next question, unless done
    known: KnownSoFar | None = None
    assumed: list[str] = []  # fields filled with a default at the end, shown as editable
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "ClarifyJobOut":
        out: dict[str, Any] = job.output or {}
        finished = job.status == "done"
        return cls(
            job_id=job.id,
            status=job.status,
            partial=not finished,
            done=bool(out.get("done")) if finished else False,
            turn=NextTurn(**out["turn"]) if out.get("turn") else None,
            known=KnownSoFar(**out["known"]) if finished and out.get("known") else None,
            assumed=list(out.get("assumed") or []) if finished else [],
            error=job.error if job.status in ("failed", "parked") else None,
        )
