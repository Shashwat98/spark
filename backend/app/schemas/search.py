"""API schemas for hybrid search and chat with notes (P2-10, D-076).

Both are jobs: POST starts one (or returns the same one still waiting), GET reads it. A
chat answer is shown while it's written (`partial`), then replaced by the validated one.
"""

import uuid
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.models import Job
from app.schemas.jobs import JobStatus

Query = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class SearchIn(BaseModel):
    q: Query
    limit: Annotated[int, Field(ge=1, le=30)] = 10


class ChatIn(BaseModel):
    question: Question


class SearchHitOut(BaseModel):
    chunk_id: uuid.UUID
    node_id: uuid.UUID
    node_type: str
    title: str
    kind: str  # content, summary or research_form
    seq: int
    locator: dict[str, Any] | None  # {"page": 4}, {"pages": [4, 5]} or {"heading_path": […]}
    snippet: str
    score: float


class SourceOut(SearchHitOut):
    n: int  # the passage number the answer cites as [n]
    where: str | None  # "p. 4", "pp. 4–5" or a heading path


class SearchJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    query: str
    vector: bool | None = None  # false: full text only (nothing to embed with)
    results: list[SearchHitOut] = []
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "SearchJobOut":
        out = job.output or {}
        return cls(
            job_id=job.id,
            status=job.status,
            query=str(job.input.get("q", "")),
            vector=out.get("vector"),
            results=out.get("results", []),
            error=job.error if job.status in ("failed", "parked") else None,
        )


class ChatJobOut(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    question: str
    answer: str = ""  # grows while `partial`; the validated answer once done
    partial: bool = True
    grounded: bool | None = None  # false: the notes didn't cover it
    citations: list[SourceOut] = []
    sources: list[SourceOut] = []  # every passage the model was given
    error: str | None = None

    @classmethod
    def from_job(cls, job: Job) -> "ChatJobOut":
        out = job.output or {}
        done = job.status == "done"
        return cls(
            job_id=job.id,
            status=job.status,
            question=str(job.input.get("question", "")),
            answer=str(out.get("answer", "")),
            partial=not done,
            grounded=out.get("grounded") if done else None,
            citations=out.get("citations", []) if done else [],
            sources=out.get("sources", []),
            error=job.error if job.status in ("failed", "parked") else None,
        )
