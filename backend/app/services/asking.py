"""Interactive jobs someone waits on: a search, a question to their notes (P2-10, D-076).

The API never calls a model: it queues the job at interactive priority and the app polls
it. Asking the same thing again while it's still queued or running returns that job.
"""

import hashlib
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Job
from app.models.jobs import PRIORITY_INTERACTIVE
from app.services import jobs as queue
from app.services.errors import NotFound


def _key(kind: str, *parts: object) -> str:
    text = "\x1f".join(str(p) for p in parts)
    return f"{kind}:{hashlib.sha256(text.encode()).hexdigest()[:32]}"


async def start(session: AsyncSession, kind: str, job_input: dict[str, Any]) -> Job:
    """Queue an interactive job, or return the same one already waiting or running."""
    key = _key(kind, *sorted(job_input.items()))
    spec = queue.JobSpec(kind, job_input, PRIORITY_INTERACTIVE, key)
    job_id = await queue.enqueue(session, spec)
    if job_id is None:
        job = await session.scalar(
            select(Job).where(Job.dedupe_key == key, Job.status.in_(("queued", "running")))
        )
    else:
        job = await session.get(Job, job_id)
    assert job is not None
    return job


async def job_of(session: AsyncSession, job_id: uuid.UUID, kind: str) -> Job:
    job = await session.get(Job, job_id)
    if job is None or job.kind != kind:
        raise NotFound(f"There's no {kind.replace('_', ' ')} job {job_id}.")
    return job
