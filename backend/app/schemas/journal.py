"""API schemas for Think with me (P2-19, D-085)."""

import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models import Job
from app.schemas.jobs import JobStatus

ENTRY_LIMIT = 20_000
MAX_TURNS = 30


class ThinkTurn(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    # Empty: the question was skipped.
    answer: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ""


class ThinkIn(BaseModel):
    """What the next question is about: the entry as the session began, and this session's
    questions and answers."""

    entry_id: uuid.UUID
    entry: Annotated[str, StringConstraints(max_length=ENTRY_LIMIT)] = ""
    turns: Annotated[list[ThinkTurn], Field(max_length=MAX_TURNS)] = []


class ThinkJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    question: str = ""  # grows while `partial`; the validated question once done
    partial: bool = True
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "ThinkJobOut":
        out = job.output or {}
        return cls(
            job_id=job.id,
            status=job.status,
            question=str(out.get("question", "")),
            partial=job.status != "done",
            error=job.error if job.status in ("failed", "parked") else None,
        )
