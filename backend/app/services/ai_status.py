"""Is the laptop's AI working? For the status pill, Settings' AI queue row and AI actions.

The worker announces itself every 15 s in `settings["worker"]`: when it was last seen and
which job kinds it has handlers for (all of them, and the LLM ones). The API combines that
with an Ollama check and the queue, so it never imports the worker or the LLM layer.

Only jobs the worker can run count. A kind with no handler yet waits in the queue without
making the pill say "Finding connections…" forever (D-071).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Job, Node, Setting

WORKER_KEY = "worker"
ANNOUNCE_EVERY = timedelta(seconds=15)
# Three missed announcements and the worker counts as stopped.
WORKER_STALE_AFTER = ANNOUNCE_EVERY * 3


async def announce(
    session: AsyncSession, kinds: list[str], llm_kinds: list[str], *, running: bool = True
) -> None:
    """The worker says it's alive (or, with running=False, that it has stopped)."""
    value = {
        "seen_at": datetime.now(UTC).isoformat(),
        "running": running,
        "kinds": sorted(kinds),
        "llm_kinds": sorted(llm_kinds),
    }
    stmt = insert(Setting).values(key=WORKER_KEY, value=value)
    await session.execute(stmt.on_conflict_do_update(index_elements=["key"], set_={"value": value}))


@dataclass(frozen=True)
class WorkerInfo:
    running: bool
    kinds: frozenset[str]
    llm_kinds: frozenset[str]


async def worker_info(session: AsyncSession, now: datetime | None = None) -> WorkerInfo:
    row = await session.get(Setting, WORKER_KEY)
    value: dict[str, Any] = row.value if row is not None and isinstance(row.value, dict) else {}
    seen = value.get("seen_at")
    fresh = False
    if isinstance(seen, str):
        age = (now or datetime.now(UTC)) - datetime.fromisoformat(seen)
        fresh = age <= WORKER_STALE_AFTER
    return WorkerInfo(
        running=bool(value.get("running")) and fresh,
        kinds=frozenset(value.get("kinds", [])),
        llm_kinds=frozenset(value.get("llm_kinds", [])),
    )


@dataclass(frozen=True)
class AiStatus:
    ollama_reachable: bool
    worker_running: bool
    working: int  # jobs that can run now (queued or running)
    paused: int  # jobs the worker handles but can't run now (no worker, or no Ollama for LLM)
    current_kind: str | None
    current_started_at: datetime | None
    current_progress: dict[str, int] | None  # a PDF's {"page", "pages"} (P2-09)
    parked: int  # jobs that need a person to look

    @property
    def available(self) -> bool:
        """Can LLM work run right now?"""
        return self.ollama_reachable and self.worker_running


async def _progress(session: AsyncSession, job_input: dict[str, Any]) -> dict[str, int] | None:
    """How far a running job has got through a PDF, from its node (`metadata.reading`)."""
    try:
        node_id = uuid.UUID(str(job_input.get("node_id")))
    except ValueError:
        return None
    node = await session.get(Node, node_id)
    reading = node.metadata_.get("reading") if node is not None else None
    if isinstance(reading, dict) and {"page", "pages"} <= reading.keys():
        return {"page": int(reading["page"]), "pages": int(reading["pages"])}
    return None


async def status(session: AsyncSession, ollama_reachable: bool) -> AiStatus:
    worker = await worker_info(session)
    rows = await session.execute(
        select(Job.kind, func.count())
        .where(Job.status.in_(("queued", "running")))
        .group_by(Job.kind)
    )
    counts: dict[str, int] = {kind: count for kind, count in rows}
    working = paused = 0
    for kind, count in counts.items():
        if kind not in worker.kinds:
            continue  # no handler yet: it waits quietly
        runnable = worker.running and (kind not in worker.llm_kinds or ollama_reachable)
        if runnable:
            working += count
        else:
            paused += count
    current = (
        await session.execute(
            select(Job.kind, Job.started_at, Job.input)
            .where(Job.status == "running")
            .order_by(Job.started_at.desc())
            .limit(1)
        )
    ).first()
    progress = await _progress(session, current.input) if current and worker.running else None
    parked = await session.scalar(
        select(func.count()).select_from(Job).where(Job.status == "parked")
    )
    return AiStatus(
        ollama_reachable=ollama_reachable,
        worker_running=worker.running,
        working=working,
        paused=paused,
        current_kind=current.kind if current and worker.running else None,
        current_started_at=current.started_at if current and worker.running else None,
        current_progress=progress,
        parked=parked or 0,
    )
