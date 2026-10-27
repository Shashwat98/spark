"""The job queue (ARCHITECTURE §5, D-063): enqueue, claim, finish, recover.

Jobs live in Postgres. A worker claims the most urgent queued job with
`FOR UPDATE SKIP LOCKED`, marks it running with a lease and increments `attempts`.
`(id, attempts)` is the claim's token: finishing, retrying or extending a job only
works while that claim is still the current one. If a worker dies, its lease runs out,
the job goes back to the queue, and a late result from the dead claim is discarded, so
work is never lost and never applied twice.
"""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from sqlalchemy import Text, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attachment, Chunk, Job, Node
from app.models.jobs import PRIORITY_BACKGROUND, PRIORITY_INTERACTIVE, PRIORITY_POST_SYNC
from app.services.nodes import INGEST_FIELDS

# A crashed or killed worker's job is retried this many times in all, then parked.
MAX_CRASH_ATTEMPTS = 4


@dataclass(frozen=True)
class JobSpec:
    kind: str
    input: dict[str, Any] = field(default_factory=dict)
    priority: int = PRIORITY_BACKGROUND
    dedupe_key: str | None = None


async def enqueue(session: AsyncSession, spec: JobSpec) -> uuid.UUID | None:
    """Queue a job. Returns its id, or None if the same work is already queued or running."""
    stmt = (
        insert(Job)
        .values(
            kind=spec.kind,
            input=spec.input,
            priority=spec.priority,
            dedupe_key=spec.dedupe_key,
        )
        .on_conflict_do_nothing(
            index_elements=["dedupe_key"],
            index_where=text("status in ('queued', 'running')"),
        )
        .returning(Job.id)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def claim(session: AsyncSession, kinds: Collection[str], lease: timedelta) -> Job | None:
    """Take the most urgent queued job of these kinds: lowest priority, then oldest."""
    if not kinds:
        return None
    next_id = (
        select(Job.id)
        .where(Job.status == "queued", Job.kind.in_(kinds), Job.run_after <= func.now())
        .order_by(Job.priority, Job.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
        .scalar_subquery()
    )
    stmt = (
        update(Job)
        .where(Job.id == next_id)
        .values(
            status="running",
            attempts=Job.attempts + 1,
            started_at=func.now(),
            lease_until=func.now() + lease,
        )
        .returning(Job)
        .execution_options(synchronize_session=False)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def _settle(
    session: AsyncSession, job_id: uuid.UUID, claimed_attempts: int, **values: Any
) -> bool:
    """Update a running job if this claim (id, attempts) is still current."""
    stmt = (
        update(Job)
        .where(Job.id == job_id, Job.attempts == claimed_attempts, Job.status == "running")
        .values(**values)
        .returning(Job.id)
        .execution_options(synchronize_session=False)
    )
    return (await session.execute(stmt)).scalar_one_or_none() is not None


async def complete(
    session: AsyncSession,
    job_id: uuid.UUID,
    attempts: int,
    output: dict[str, Any] | None,
    prompt: dict[str, str | None],
) -> bool:
    return await _settle(
        session,
        job_id,
        attempts,
        status="done",
        output=output,
        error=None,
        lease_until=None,
        finished_at=func.now(),
        **prompt,
    )


async def report(
    session: AsyncSession, job_id: uuid.UUID, attempts: int, output: dict[str, Any]
) -> bool:
    """Save a running job's partial output (an answer as it's written, P2-10), while this
    claim is current. The finished output replaces it."""
    return await _settle(session, job_id, attempts, output=output)


async def interactive_waiting(session: AsyncSession) -> bool:
    """Is an interactive job (someone waiting on the screen) queued and ready to run?"""
    waiting = await session.scalar(
        select(Job.id)
        .where(
            Job.status == "queued",
            Job.priority <= PRIORITY_INTERACTIVE,
            Job.run_after <= func.now(),
        )
        .limit(1)
    )
    return waiting is not None


async def retry(
    session: AsyncSession, job_id: uuid.UUID, attempts: int, error: str, delay: timedelta
) -> bool:
    return await _settle(
        session,
        job_id,
        attempts,
        status="queued",
        error=error,
        lease_until=None,
        run_after=func.now() + delay,
    )


async def stop(
    session: AsyncSession, job_id: uuid.UUID, attempts: int, status: str, error: str
) -> bool:
    """Park (needs a look) or fail (a bug) a job for good."""
    return await _settle(
        session,
        job_id,
        attempts,
        status=status,
        error=error,
        lease_until=None,
        finished_at=func.now(),
    )


async def release(session: AsyncSession, job_id: uuid.UUID, attempts: int) -> bool:
    """Hand a job back untouched (the worker is shutting down); the attempt doesn't count."""
    return await _settle(
        session, job_id, attempts, status="queued", attempts=attempts - 1, lease_until=None
    )


async def extend_lease(
    session: AsyncSession, job_id: uuid.UUID, attempts: int, lease: timedelta
) -> bool:
    return await _settle(session, job_id, attempts, lease_until=func.now() + lease)


async def recover_expired(session: AsyncSession) -> int:
    """Running jobs whose lease ran out (their worker died) go back to the queue.

    A job that has already been tried MAX_CRASH_ATTEMPTS times is parked instead, so a
    job that kills the worker can't loop forever. Returns how many were recovered.
    """
    expired = (Job.status == "running", Job.lease_until < func.now())
    await session.execute(
        update(Job)
        .where(*expired, Job.attempts >= MAX_CRASH_ATTEMPTS)
        .values(
            status="parked",
            error="The worker stopped in the middle of this job several times.",
            lease_until=None,
            finished_at=func.now(),
        )
        .execution_options(synchronize_session=False)
    )
    requeued = await session.execute(
        update(Job)
        .where(*expired)
        .values(status="queued", lease_until=None)
        .returning(Job.id)
        .execution_options(synchronize_session=False)
    )
    return len(requeued.all())


# ---------------------------------------------------------------- work for synced rows

# Journal entries are read too (P2-17, D-083): chunked and embedded for search and chat,
# always on the local model since they are private.
CAPTURE_TYPES = frozenset({"note", "idea", "source", "journal_entry"})
CONTENT_FIELDS = INGEST_FIELDS  # an edit to these is read again (D-073)


@dataclass(frozen=True)
class Arrival:
    """A row a sync push just wrote: new, or changed in these columns."""

    table: str
    row: Any
    created: bool
    changed: frozenset[str] = frozenset()


def jobs_for(arrival: Arrival) -> list[JobSpec]:
    """The processing a synced row needs (ARCHITECTURE §4 "Loop", D-023)."""
    row = arrival.row
    if getattr(row, "deleted_at", None) is not None:
        return []
    row_id = str(row.id)
    if arrival.table == "nodes" and row.type in CAPTURE_TYPES:
        # Metadata changes on a push only when the device changed what ingestion reads
        # ("Also save the PDF"), and then the capture is unprocessed again.
        unprocessed = "metadata_" in arrival.changed and not row.metadata_.get("processed")
        # A Distill proposal (P2-20, D-086) is read once it's kept.
        kept = (
            "status" in arrival.changed
            and row.status == "active"
            and not row.metadata_.get("processed")
        )
        if arrival.created or arrival.changed & CONTENT_FIELDS or unprocessed or kept:
            return [JobSpec("ingest_node", {"node_id": row_id}, dedupe_key=f"ingest_node:{row_id}")]
    if arrival.table == "events" and arrival.created:
        if row.kind == "quick_log":
            return [
                JobSpec(
                    "map_quick_log",
                    {"event_id": row_id},
                    PRIORITY_POST_SYNC,
                    f"map_quick_log:{row_id}",
                )
            ]
        if row.kind == "distill_requested":
            return [
                JobSpec(
                    "distill_journal",
                    {"event_id": row_id, "node_id": str(row.node_id)},
                    PRIORITY_POST_SYNC,
                    f"distill_journal:{row.node_id}",
                )
            ]
    return []


async def sweep_unprocessed(session: AsyncSession) -> int:
    """Queue ingestion for captures that never had it: Phase 1's backlog, and anything a
    lost job left behind. A capture whose ingest already ran (even parked) is left alone;
    an edit queues it again through sync. Also, with no ingest of theirs open: links that
    were left waiting for PDF reading (before P2-09), and PDF files that arrived but
    weren't read. Returns how many were queued.
    """
    never_tried = (
        select(Node.id)
        .where(
            Node.deleted_at.is_(None),
            Node.status == "active",  # not a Distill proposal waiting to be kept
            Node.type.in_(CAPTURE_TYPES),
            Node.metadata_["processed"].as_boolean().is_(False),
            ~select(Job.id)
            .where(Job.dedupe_key == func.concat("ingest_node:", func.cast(Node.id, Text)))
            .exists(),
        )
        .order_by(Node.created_at)
    )
    open_ingest = (
        select(Job.id)
        .where(
            Job.kind == "ingest_node",
            Job.status.in_(("queued", "running")),
            Job.input["node_id"].astext == func.cast(Node.id, Text),
        )
        .exists()
    )
    file_arrived = (
        select(Attachment.id)
        .where(
            Attachment.node_id == Node.id,
            Attachment.deleted_at.is_(None),
            Attachment.storage_path.is_not(None),
        )
        .exists()
    )
    ingest_status = Node.metadata_["ingest"]["status"].astext
    waiting = (
        select(Node.id)
        .where(
            Node.deleted_at.is_(None),
            Node.type == "source",
            Node.metadata_["processed"].as_boolean().is_(False),
            (ingest_status == "waiting_pdf") | ((ingest_status == "waiting_file") & file_arrived),
            ~open_ingest,
        )
        .order_by(Node.created_at)
    )
    queued = 0
    for node_id in [*await session.scalars(never_tried), *await session.scalars(waiting)]:
        key = f"ingest_node:{node_id}"
        spec = JobSpec("ingest_node", {"node_id": str(node_id)}, dedupe_key=key)
        queued += await enqueue(session, spec) is not None
    return queued


async def sweep_unembedded(session: AsyncSession) -> int:
    """Queue embedding for nodes with chunks no job is embedding (a summary written as an
    embed job finished, or a lost job). Returns how many were queued."""
    open_jobs = select(Job.dedupe_key).where(
        Job.kind == "embed_node", Job.status.in_(("queued", "running"))
    )
    missing = (
        select(Chunk.node_id)
        .join(Node, Node.id == Chunk.node_id)
        .where(Chunk.embedding.is_(None), Node.deleted_at.is_(None))
        .where(func.concat("embed_node:", func.cast(Chunk.node_id, Text)).not_in(open_jobs))
        .distinct()
    )
    queued = 0
    for node_id in await session.scalars(missing):
        spec = JobSpec(
            "embed_node", {"node_id": str(node_id)}, PRIORITY_POST_SYNC, f"embed_node:{node_id}"
        )
        queued += await enqueue(session, spec) is not None
    return queued


async def sweep_unlinked(session: AsyncSession, types: Collection[str]) -> int:
    """Queue link suggestions (P2-11) for nodes of these types with embedded chunks that
    never had a `link_suggest` job: nodes embedded before it existed, or a lost job.
    Returns how many were queued."""
    never_tried = (
        select(Node.id)
        .where(
            Node.deleted_at.is_(None),
            Node.status == "active",
            Node.type.in_(types),
            select(Chunk.id).where(Chunk.node_id == Node.id, Chunk.embedding.is_not(None)).exists(),
            ~select(Job.id)
            .where(Job.dedupe_key == func.concat("link_suggest:", func.cast(Node.id, Text)))
            .exists(),
        )
        .order_by(Node.created_at)
    )
    queued = 0
    for node_id in await session.scalars(never_tried):
        spec = JobSpec(
            "link_suggest", {"node_id": str(node_id)}, dedupe_key=f"link_suggest:{node_id}"
        )
        queued += await enqueue(session, spec) is not None
    return queued


async def enqueue_for(session: AsyncSession, arrivals: Sequence[Arrival]) -> int:
    """Queue the processing for rows that just arrived. Returns how many jobs were queued."""
    queued = 0
    for arrival in arrivals:
        for spec in jobs_for(arrival):
            queued += await enqueue(session, spec) is not None
    return queued
