"""AI status and the job list (P2-05, ARCHITECTURE §3 "Jobs"). Reads only: no LLM calls here."""

import time
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import Job
from app.schemas.jobs import CurrentJob, JobOut, JobProgress, JobStatus, LlmStatusOut
from app.services import ai_status
from app.services.ollama import ollama_reachable

router = APIRouter(tags=["llm"])

# Phones poll the status; Ollama is asked at most this often.
OLLAMA_CHECK_SECONDS = 10.0
_ollama_cache: dict[str, tuple[float, bool]] = {}


async def _ollama_ok() -> bool:
    root = get_settings().ollama_root
    checked = _ollama_cache.get(root)
    if checked is None or time.monotonic() - checked[0] > OLLAMA_CHECK_SECONDS:
        checked = (time.monotonic(), await ollama_reachable(root))
        _ollama_cache[root] = checked
    return checked[1]


@router.get("/llm/status")
async def llm_status(session: Annotated[AsyncSession, Depends(get_session)]) -> LlmStatusOut:
    s = await ai_status.status(session, await _ollama_ok())
    current = (
        CurrentJob(
            kind=s.current_kind,
            started_at=s.current_started_at,
            progress=JobProgress(**s.current_progress) if s.current_progress else None,
        )
        if s.current_kind
        else None
    )
    return LlmStatusOut(
        ollama_reachable=s.ollama_reachable,
        worker_running=s.worker_running,
        available=s.available,
        working=s.working,
        paused=s.paused,
        current_job=current,
        parked=s.parked,
    )


@router.get("/jobs")
async def list_jobs(
    session: Annotated[AsyncSession, Depends(get_session)],
    status: JobStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[JobOut]:
    """Jobs, newest first, optionally of one status."""
    query = select(Job).order_by(Job.created_at.desc()).limit(limit)
    if status is not None:
        query = query.where(Job.status == status)
    return [JobOut.model_validate(job) for job in await session.scalars(query)]
