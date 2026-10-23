"""Phase 2 tables (P2-02): jobs, chunks, radar_queries, attachments."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attachment, Chunk, Job, Node, RadarQuery
from app.models.ingest import EMBED_DIM, MAX_ATTACHMENT_BYTES
from tests.factories import syncable

SHA = "a" * 64


def idea(**fields: Any) -> Node:
    return Node(**syncable(type="idea", title="Solar sails", **fields))


def unit_vector(axis: int) -> list[float]:
    return [1.0 if i == axis else 0.0 for i in range(EMBED_DIM)]


async def refused(session: AsyncSession, row: Any) -> bool:
    savepoint = await session.begin_nested()
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        await savepoint.rollback()
        return True
    return False


# ---------------------------------------------------------------- jobs


async def test_job_defaults(session: AsyncSession) -> None:
    job = Job(kind="embed", input={"node_id": str(uuid.uuid4())})
    session.add(job)
    await session.flush()
    await session.refresh(job)

    assert (job.status, job.priority, job.attempts) == ("queued", 100, 0)
    assert job.run_after is not None and job.lease_until is None


async def test_the_same_work_cant_be_queued_twice(session: AsyncSession) -> None:
    session.add(Job(kind="embed", dedupe_key="embed:n1"))
    await session.flush()

    assert await refused(session, Job(kind="embed", dedupe_key="embed:n1"))


async def test_finished_work_can_be_queued_again(session: AsyncSession) -> None:
    session.add(Job(kind="embed", dedupe_key="embed:n1", status="done"))
    session.add(Job(kind="embed", dedupe_key="embed:n1", status="parked"))
    session.add(Job(kind="embed", dedupe_key="embed:n1"))
    await session.flush()


async def test_job_status_is_checked(session: AsyncSession) -> None:
    assert await refused(session, Job(kind="embed", status="sleeping"))


# ---------------------------------------------------------------- chunks


async def test_chunks_store_vectors_and_find_the_nearest(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()
    for seq in range(3):
        session.add(
            Chunk(
                node_id=node.id,
                kind="content",
                seq=seq,
                text=f"chunk {seq}",
                embedding=unit_vector(seq),
                embedding_model="nomic-embed-text",
            )
        )
    await session.flush()

    nearest = await session.scalar(
        select(Chunk.seq).order_by(Chunk.embedding.cosine_distance(unit_vector(2))).limit(1)
    )
    assert nearest == 2


async def test_a_chunk_is_written_before_it_is_embedded(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()
    chunk = Chunk(node_id=node.id, kind="summary", seq=0, text="Short.")
    session.add(chunk)
    await session.flush()

    assert chunk.embedding is None and chunk.embedding_model is None


async def test_chunk_positions_are_unique_per_node_and_kind(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()
    session.add(Chunk(node_id=node.id, kind="content", seq=0, text="a"))
    session.add(Chunk(node_id=node.id, kind="summary", seq=0, text="b"))
    await session.flush()

    assert await refused(session, Chunk(node_id=node.id, kind="content", seq=0, text="c"))


async def test_full_text_search_over_chunks(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()
    session.add(Chunk(node_id=node.id, kind="content", seq=0, text="Ion thrusters erode."))
    session.add(Chunk(node_id=node.id, kind="content", seq=1, text="Sails need no fuel."))
    await session.flush()

    found = await session.scalars(
        select(Chunk.seq).where(
            text("to_tsvector('english', text) @@ plainto_tsquery('english', 'thruster')")
        )
    )
    assert list(found) == [0]


async def test_chunks_go_when_their_node_is_hard_deleted(session: AsyncSession) -> None:
    # Nodes are tombstoned in normal use; the cascade only matters for a real delete.
    node = idea()
    session.add(node)
    await session.flush()
    session.add(Chunk(node_id=node.id, kind="content", seq=0, text="a"))
    await session.flush()

    await session.execute(text("DELETE FROM nodes WHERE id = :id"), {"id": node.id})
    assert await session.scalar(select(Chunk.id)) is None


# ---------------------------------------------------------------- radar queries


async def test_radar_queries_default_to_both_sources(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()
    query = RadarQuery(idea_node_id=node.id, query="solar sail trajectory optimisation")
    session.add(query)
    await session.flush()
    await session.refresh(query)

    assert query.sources == ["arxiv", "semantic_scholar"]
    assert query.active is True and query.last_run_at is None


# ---------------------------------------------------------------- attachments


def attachment(node_id: uuid.UUID, **fields: Any) -> Attachment:
    values = {
        "node_id": node_id,
        "filename": "paper.pdf",
        "mime_type": "application/pdf",
        "size_bytes": 1024,
        "sha256": SHA,
    } | fields
    return Attachment(**syncable(**values))


async def test_attachments_get_a_server_seq(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()
    row = attachment(node.id)
    session.add(row)
    await session.flush()

    assert row.server_seq > node.server_seq
    assert row.storage_path is None


@pytest.mark.parametrize(
    "fields",
    [
        {"size_bytes": MAX_ATTACHMENT_BYTES + 1},
        {"size_bytes": -1},
        {"sha256": "A" * 64},
        {"sha256": "abc"},
    ],
)
async def test_attachment_limits_are_enforced(
    session: AsyncSession, fields: dict[str, Any]
) -> None:
    node = idea()
    session.add(node)
    await session.flush()

    assert await refused(session, attachment(node.id, **fields))


async def test_a_50_mb_attachment_is_allowed(session: AsyncSession) -> None:
    node = idea()
    session.add(node)
    await session.flush()

    assert not await refused(session, attachment(node.id, size_bytes=MAX_ATTACHMENT_BYTES))
