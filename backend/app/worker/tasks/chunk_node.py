"""`chunk_node`: cut a node's text into chunks (P2-08, D-074). No LLM.

Reads `node_text` (a link's page plus your note, or a body), chunks it, and replaces the
node's `content` and `summary` chunks. The same text again changes nothing (its hash is in
`metadata.chunked`). Then it queues the embedding and, for anything longer than one
chunk, the summary. Research-form chunks belong to P2-12 and are left alone.
"""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, func, select

from app.db import get_sessionmaker
from app.ingest.chunker import chunk
from app.ingest.text import node_text
from app.models import Chunk, Node
from app.models.jobs import PRIORITY_POST_SYNC
from app.services import jobs as queue
from app.worker.handlers import JobContext, handler


def embed_job(node_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "embed_node", {"node_id": str(node_id)}, PRIORITY_POST_SYNC, f"embed_node:{node_id}"
    )


def summarise_job(node_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "summarise_node", {"node_id": str(node_id)}, dedupe_key=f"summarise_node:{node_id}"
    )


@handler("chunk_node", uses_llm=False)
async def chunk_node(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id, with_for_update=True)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        text = await node_text(session, node)
        sha = hashlib.sha256(text.encode()).hexdigest()
        existing = await session.scalar(
            select(func.count())
            .select_from(Chunk)
            .where(Chunk.node_id == node_id, Chunk.kind == "content")
        )
        if text and existing and node.metadata_.get("chunked", {}).get("sha256") == sha:
            await queue.enqueue(session, embed_job(node_id))  # in case any are missing
            return {"skipped": "unchanged", "chunks": existing}

        await session.execute(
            delete(Chunk).where(Chunk.node_id == node_id, Chunk.kind.in_(("content", "summary")))
        )
        pieces = chunk(text) if text else []
        for piece in pieces:
            session.add(
                Chunk(
                    node_id=node_id,
                    kind="content",
                    seq=piece.seq,
                    text=piece.text,
                    locator=piece.locator,
                    token_count=piece.token_count,
                )
            )
        metadata = {k: v for k, v in node.metadata_.items() if k != "summary"}
        metadata["chunked"] = {
            "sha256": sha,
            "count": len(pieces),
            "at": datetime.now(UTC).isoformat(),
        }
        node.metadata_ = metadata  # server-owned; updated_at stays the person's
        if pieces:
            await queue.enqueue(session, embed_job(node_id))
        if len(pieces) > 1:
            await queue.enqueue(session, summarise_job(node_id))
    return {"chunks": len(pieces), "tokens": sum(p.token_count for p in pieces)}
