"""Hybrid search over chunks (P2-10, ARCHITECTURE §6, D-076).

Two rankings of the same chunks, merged:
- **Full text:** the query's words (`plainto_tsquery('english', …)`, stemmed, stop words
  dropped) joined with OR, against the GIN index on `to_tsvector('english', text)`, ranked
  by `ts_rank_cd`, so chunks with more of the words rank higher. Requiring every word (as
  `websearch_to_tsquery` does) misses the passage that answers a question asked in plain
  words: "What BLEU score did the Transformer reach…" against an abstract with no "reach".
- **Vector:** cosine distance to the query's embedding (HNSW index), only over chunks
  embedded with the current model.

They're merged by reciprocal rank fusion (`fuse`, k = 60): a chunk's score is the sum of
1 / (k + rank) over the lists it's in, so agreeing lists win without tuning weights.
Then at most `per_node` chunks per note, so one long PDF can't fill the results.

Only live, visible nodes count: not deleted, not archived, and not a radar paper that
hasn't been kept. The query vector comes from the worker (no model call here); this module
is plain SQL.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Text, cast, func, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Node

RRF_K = 60
CANDIDATES = 40  # from each list before fusing
SNIPPET_CHARS = 280


@dataclass(frozen=True)
class Hit:
    chunk_id: uuid.UUID
    node_id: uuid.UUID
    node_type: str
    title: str
    private: bool
    kind: str  # content, summary or research_form
    seq: int
    locator: dict[str, Any] | None
    text: str
    score: float
    text_rank: int | None  # 1-based place in the full-text list, if it was there
    vector_rank: int | None

    @property
    def snippet(self) -> str:
        flat = " ".join(self.text.split())
        return flat if len(flat) <= SNIPPET_CHARS else flat[: SNIPPET_CHARS - 1] + "…"

    def as_json(self) -> dict[str, Any]:
        return {
            "chunk_id": str(self.chunk_id),
            "node_id": str(self.node_id),
            "node_type": self.node_type,
            "title": self.title,
            "kind": self.kind,
            "seq": self.seq,
            "locator": self.locator,
            "snippet": self.snippet,
            "score": round(self.score, 6),
        }


def fuse(*rankings: Sequence[uuid.UUID], k: int = RRF_K) -> dict[uuid.UUID, float]:
    """Reciprocal rank fusion: each id scores the sum of 1 / (k + rank) over the lists."""
    scores: dict[uuid.UUID, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return scores


def _visible() -> list[Any]:
    return [Node.deleted_at.is_(None), Node.status == "active"]


async def text_ranking(
    session: AsyncSession, query: str, limit: int = CANDIDATES
) -> list[uuid.UUID]:
    # Any of the words: plainto_tsquery's ANDs become ORs.
    tsquery = cast(
        func.replace(cast(func.plainto_tsquery("english", query), Text), "&", "|"), TSQUERY
    )
    document = func.to_tsvector("english", Chunk.text)  # the GIN index's own expression
    rows = await session.scalars(
        select(Chunk.id)
        .join(Node, Node.id == Chunk.node_id)
        .where(document.op("@@")(tsquery), *_visible())
        .order_by(func.ts_rank_cd(document, tsquery).desc(), Chunk.id)
        .limit(limit)
    )
    return list(rows)


async def vector_ranking(
    session: AsyncSession, vector: list[float], model: str, limit: int = CANDIDATES
) -> list[uuid.UUID]:
    rows = await session.scalars(
        select(Chunk.id)
        .join(Node, Node.id == Chunk.node_id)
        .where(Chunk.embedding.is_not(None), Chunk.embedding_model == model, *_visible())
        .order_by(Chunk.embedding.cosine_distance(vector), Chunk.id)
        .limit(limit)
    )
    return list(rows)


async def hybrid(
    session: AsyncSession,
    query: str,
    vector: list[float] | None,
    model: str | None,
    *,
    limit: int = 10,
    per_node: int = 2,
) -> list[Hit]:
    """The best chunks for a query, full text and vector merged. With no vector (nothing
    embedded yet, or no embedding model), it's full text alone."""
    by_text = await text_ranking(session, query)
    by_vector = await vector_ranking(session, vector, model) if vector and model else []
    scores = fuse(by_text, by_vector)
    if not scores:
        return []
    rows = await session.execute(
        select(Chunk, Node.type, Node.title, Node.private)
        .join(Node, Node.id == Chunk.node_id)
        .where(Chunk.id.in_(scores))
    )
    text_place = {chunk_id: i for i, chunk_id in enumerate(by_text, start=1)}
    vector_place = {chunk_id: i for i, chunk_id in enumerate(by_vector, start=1)}
    hits = [
        Hit(
            chunk_id=chunk.id,
            node_id=chunk.node_id,
            node_type=node_type,
            title=title,
            private=private,
            kind=chunk.kind,
            seq=chunk.seq,
            locator=chunk.locator,
            text=chunk.text,
            score=scores[chunk.id],
            text_rank=text_place.get(chunk.id),
            vector_rank=vector_place.get(chunk.id),
        )
        for chunk, node_type, title, private in rows
    ]
    hits.sort(key=lambda h: (-h.score, str(h.chunk_id)))
    chosen: list[Hit] = []
    per: dict[uuid.UUID, int] = {}
    for hit in hits:
        if per.get(hit.node_id, 0) >= per_node:
            continue
        per[hit.node_id] = per.get(hit.node_id, 0) + 1
        chosen.append(hit)
        if len(chosen) == limit:
            break
    return chosen
