"""Run one `llm_check` job end to end against the laptop's Ollama (P2-04).

    uv run python scripts/llm_smoke.py "Solar sails need no fuel."

Queues the job in the database from .env, runs it with an in-process worker (only this
handler), prints the stored job, then deletes it so the queue stays clean.
"""

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import Job
from app.services import jobs as queue
from app.services.jobs import JobSpec
from app.services.ollama import ollama_reachable
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker


async def main(text: str) -> int:
    settings = get_settings()
    async with get_sessionmaker()() as session, session.begin():
        job_id = await queue.enqueue(session, JobSpec("llm_check", {"text": text}, priority=10))
    assert job_id is not None
    worker = Worker(
        get_sessionmaker(),
        lambda: ollama_reachable(settings.ollama_root),
        {"llm_check": HANDLERS["llm_check"]},
    )
    started = time.perf_counter()
    try:
        while True:
            async with get_sessionmaker()() as session:
                job = await session.get(Job, job_id)
            assert job is not None
            if job.status in ("done", "parked", "failed"):
                break
            if not await worker.run_once():
                await asyncio.sleep(1)
    finally:
        await worker.close()
        async with get_sessionmaker()() as session, session.begin():
            await session.execute(delete(Job).where(Job.id == job_id))
        await get_engine().dispose()
    print(f"status   {job.status} after {time.perf_counter() - started:.1f} s, {job.attempts} try")
    print(f"prompt   {job.prompt_name} {job.prompt_version} on {job.model}")
    print(f"output   {job.output}")
    if job.error:
        print(f"error    {job.error}")
    return 0 if job.status == "done" else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "Solar sails need no fuel.")))
