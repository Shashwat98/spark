"""`chunk_node`: cut a node's text into chunks (P2-08, D-074). No LLM.

Reads `node_text` (a link's page plus your note, a PDF's pages, or a body), chunks it, and
replaces the node's `content` and `summary` chunks. The same text again changes nothing
(its hash is in `metadata.chunked`). Then it queues the embedding and, for anything
longer than one chunk, the summary: a big PDF's at the lowest priority (D-066, D-075), so
it's searchable within minutes and summarised after everything else. Research-form
chunks are left alone here; for an idea it applies the research form and queues a new one
from Spark when needed (P2-12, services/research_forms.py).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_sessionmaker
from app.ingest.chunker import chunk
from app.ingest.text import Segments, fingerprint, node_text
from app.models import Chunk, Node
from app.models.jobs import PRIORITY_BACKGROUND, PRIORITY_LOWEST, PRIORITY_POST_SYNC
from app.services import jobs as queue
from app.services import research_forms
from app.worker.handlers import JobContext, handler


def embed_job(node_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "embed_node", {"node_id": str(node_id)}, PRIORITY_POST_SYNC, f"embed_node:{node_id}"
    )


# A PDF longer than this is big: its summaries wait for everything else (D-075).
BIG_PDF_PAGES = 30


def pdf_pages(node: Node) -> int:
    pdf = node.metadata_.get("pdf")
    return int(pdf.get("pages", 0)) if isinstance(pdf, dict) else 0


def summarise_job(node: Node) -> queue.JobSpec:
    big = pdf_pages(node) > BIG_PDF_PAGES
    return queue.JobSpec(
        "summarise_node",
        {"node_id": str(node.id)},
        PRIORITY_LOWEST if big else PRIORITY_BACKGROUND,
        f"summarise_node:{node.id}",
    )


async def _research_form(session: AsyncSession, node: Node, text: Segments) -> None:
    """An idea gets a research form (P2-12); a node that stopped being an idea loses its
    form's chunk and radar queries (the form itself stays in its metadata)."""
    await research_forms.apply(session, node)
    if isinstance(text, str) and research_forms.needs_form(node, text):
        await queue.enqueue(session, research_forms.job(node.id))


@handler("chunk_node", uses_llm=False)
async def chunk_node(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id, with_for_update=True)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        text = await node_text(session, node)
        sha = fingerprint(text)
        existing = await session.scalar(
            select(func.count())
            .select_from(Chunk)
            .where(Chunk.node_id == node_id, Chunk.kind == "content")
        )
        await _research_form(session, node, text)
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
            await queue.enqueue(session, summarise_job(node))
    return {"chunks": len(pieces), "tokens": sum(p.token_count for p in pieces)}
