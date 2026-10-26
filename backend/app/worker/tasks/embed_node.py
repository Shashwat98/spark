"""`embed_node`: embed a node's chunks (P2-08, ARCHITECTURE §6, D-074).

Embeds every chunk of the node (content, summary, research form) that has no embedding, or
one from another model, in batches of 16, with the model's document prefix and the node's
title for context. `embedding_model` is recorded on each chunk. It keeps going until none
are left, so chunks added while it runs (a summary) are embedded too. Then it queues
`link_suggest` for the node (P2-11), if it can have suggestions: not a radar paper
waiting to be kept, or a journal entry.
"""

import uuid
from typing import Any

from sqlalchemy import or_, select

from app.db import get_sessionmaker
from app.llm import client
from app.llm.embeddings import document_prefix
from app.llm.router import LlmNotConfigured, route
from app.models import Chunk, Node
from app.services import jobs as queue
from app.services import suggestions
from app.worker.handlers import JobContext, Park, handler

BATCH = 16


def link_job(node_id: uuid.UUID) -> queue.JobSpec:
    """Suggest links once the node's chunks are embedded (P2-11). Again after its summary
    is embedded: only pairs not judged yet are judged."""
    return queue.JobSpec(
        "link_suggest", {"node_id": str(node_id)}, dedupe_key=f"link_suggest:{node_id}"
    )


def embedding_input(prefix: str, title: str, text: str) -> str:
    return f"{prefix}{title}\n\n{text}"


@handler("embed_node", uses_llm=True)
async def embed_node(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        title, private = node.title, node.private
        linkable = suggestions.suggestable(node)  # not a radar paper, a journal entry…
    try:
        chosen = route("embed", private=private, kind="embed")
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc
    ctx.prompt = {"prompt_name": None, "prompt_version": None, "model": chosen.model}
    prefix = document_prefix(chosen.model)

    embedded = 0
    while True:
        async with get_sessionmaker()() as session:
            batch = list(
                await session.scalars(
                    select(Chunk)
                    .where(
                        Chunk.node_id == node_id,
                        or_(Chunk.embedding.is_(None), Chunk.embedding_model != chosen.model),
                    )
                    .order_by(Chunk.kind, Chunk.seq)
                    .limit(BATCH)
                )
            )
        if not batch:
            if embedded and linkable:
                async with get_sessionmaker()() as session, session.begin():
                    await queue.enqueue(session, link_job(node_id))
            return {"embedded": embedded, "model": chosen.model}
        vectors = await client.embed(
            chosen, [embedding_input(prefix, title, c.text) for c in batch]
        )
        async with get_sessionmaker()() as session, session.begin():
            for chunk, vector in zip(batch, vectors, strict=True):
                current = await session.get(Chunk, chunk.id)
                if current is not None:  # re-chunked meanwhile: the new chunks come next
                    current.embedding = vector
                    current.embedding_model = chosen.model
        embedded += len(batch)
