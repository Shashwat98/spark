"""Suggested links: candidates, saving the judge's verdicts, and their stats (P2-11).

ARCHITECTURE §8, D-077. Plain SQL; the worker's `link_suggest` job calls the model.

1. **Candidates:** for a node's embedded chunks (a sample of at most QUERY_CHUNKS), the
   nearest chunks of other nodes by cosine similarity; each node keeps its best chunk.
   Pairs are skipped when they have ever had an edge, either way round, of any status (a
   live `dismissed` edge is the memory that it's never suggested again, D-068), or were
   judged before. Journal entries stay out until Distill (P2-20) brings their ideas in.
   The best MAX_CANDIDATES at or above MIN_SIMILARITY go to the judge.
2. **Saving:** every verdict is a `link_suggestions` row, related or not, so a pair is
   judged once. Related pairs score `similarity × strength`, idea↔source pairs 1.25× more
   (they're what the brain is for); the best few at or above MIN_SCORE become `suggested`
   edges with a reason and `expires_at = now + 30 days`, from the node to its neighbour
   (for `extends`, from the neighbour that builds on it, which is how the judge reads it).
3. **Fading** needs no job: a suggestion past `expires_at` is hidden wherever suggestions
   are read (the local graph, the device's `isLiveSuggestion`), and counts as faded here.
4. **Stats:** keep/dismiss per pair type, prompt version and model, read from the edges'
   current status, so keeping, dismissing and Undo on any device (through sync) count.
"""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Edge, LinkSuggestion, Node
from app.services.common import now
from app.services.wikilinks import LAPTOP

SUGGESTABLE_TYPES = ("note", "idea", "source", "topic", "person", "goal")
QUERY_CHUNKS = 16  # a long PDF is sampled evenly
NEIGHBOURS_PER_CHUNK = 30
MAX_CANDIDATES = 10
MIN_SIMILARITY = 0.55
MAX_SUGGESTIONS = 3  # per node: the graph's 12 o'clock slots (SCREENS §4.3)
MIN_SCORE = 0.5  # tuned on docs/evals/link_judge.json (D-077)
STRENGTH = {"strong": 1.0, "some": 0.75, "weak": 0.4}
IDEA_SOURCE_WEIGHT = 1.25
FADE_AFTER = timedelta(days=30)
SNIPPET_CHARS = 500
SUBJECT_CHARS = 1200

# Ids of suggested edges: uuid5 of (src, dst, type), so saving the same verdict twice
# can't make two rows.
SUGGESTIONS_NAMESPACE = uuid.UUID("6f1d3c52-8a8e-4c0b-9a59-6d1f2b7c4e11")


def suggestion_edge_id(src: uuid.UUID, dst: uuid.UUID, edge_type: str) -> uuid.UUID:
    return uuid.uuid5(SUGGESTIONS_NAMESPACE, f"{src}>{dst}>{edge_type}")


def pair_type(a: str, b: str) -> str:
    """The suggestion type: the two node types, sorted ("idea-source")."""
    return "-".join(sorted((a, b)))


def score(similarity: float, strength: str, types: tuple[str, str]) -> float:
    weight = IDEA_SOURCE_WEIGHT if pair_type(*types) == "idea-source" else 1.0
    return similarity * STRENGTH[strength] * weight


def suggestable(node: Node) -> bool:
    return (
        node.deleted_at is None
        and node.status == "active"
        and node.type in SUGGESTABLE_TYPES
        and not (node.type == "goal" and (node.metadata_ or {}).get("draft"))  # P3-04, D-102
    )


def clip(text: str, limit: int) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def spread[T](items: Sequence[T], count: int) -> list[T]:
    """At most `count` items, evenly spaced, first and last included."""
    if len(items) <= count:
        return list(items)
    if count == 1:
        return [items[0]]
    step = (len(items) - 1) / (count - 1)
    return [items[round(i * step)] for i in range(count)]


@dataclass(frozen=True)
class Candidate:
    node_id: uuid.UUID
    type: str
    title: str
    private: bool
    similarity: float
    snippet: str  # the node's summary, or its best-matching chunk


async def subject_text(session: AsyncSession, node: Node) -> str:
    """What the judge reads about the node itself: its summary, or its first chunk."""
    summary = node.metadata_.get("summary")
    if isinstance(summary, str) and summary.strip():
        return clip(summary, SUBJECT_CHARS)
    first = await session.scalar(
        select(Chunk.text)
        .where(Chunk.node_id == node.id, Chunk.kind == "content")
        .order_by(Chunk.seq)
        .limit(1)
    )
    return clip(first or node.body or "", SUBJECT_CHARS)


async def _already_paired(session: AsyncSession, node_id: uuid.UUID) -> set[uuid.UUID]:
    """Nodes that have ever had an edge with this one, or were judged with it."""
    edges = await session.execute(
        select(Edge.src, Edge.dst).where(or_(Edge.src == node_id, Edge.dst == node_id))
    )
    judged = await session.execute(
        select(LinkSuggestion.node_id, LinkSuggestion.candidate_id).where(
            or_(LinkSuggestion.node_id == node_id, LinkSuggestion.candidate_id == node_id)
        )
    )
    return {a if b == node_id else b for a, b in [*edges.all(), *judged.all()]}


async def candidates(
    session: AsyncSession, node: Node, model: str, *, limit: int = MAX_CANDIDATES
) -> list[Candidate]:
    """The nearest other nodes to this one, by their best chunk, not yet paired with it."""
    own = (
        await session.execute(
            select(Chunk.id)
            .where(
                Chunk.node_id == node.id,
                Chunk.embedding.is_not(None),
                Chunk.embedding_model == model,
            )
            .order_by(Chunk.kind, Chunk.seq)
        )
    ).scalars()
    sample = spread(list(own), QUERY_CHUNKS)
    if not sample:
        return []
    vectors = (await session.scalars(select(Chunk.embedding).where(Chunk.id.in_(sample)))).all()
    skip = await _already_paired(session, node.id) | {node.id}

    best: dict[uuid.UUID, tuple[float, uuid.UUID]] = {}
    for vector in vectors:
        distance = Chunk.embedding.cosine_distance(vector)
        rows = await session.execute(
            select(Chunk.node_id, Chunk.id, (1 - distance).label("similarity"))
            .join(Node, Node.id == Chunk.node_id)
            .where(
                Chunk.embedding.is_not(None),
                Chunk.embedding_model == model,
                Chunk.node_id != node.id,
                Node.deleted_at.is_(None),
                Node.status == "active",
                Node.type.in_(SUGGESTABLE_TYPES),
                Node.metadata_["draft"].astext.is_distinct_from(
                    "true"
                ),  # a goal being talked through
            )
            .order_by(distance, Chunk.id)
            .limit(NEIGHBOURS_PER_CHUNK)
        )
        for other, chunk_id, similarity in rows:
            if other not in skip and similarity > best.get(other, (-1.0, chunk_id))[0]:
                best[other] = (float(similarity), chunk_id)

    chosen = sorted(
        (
            (sim, other, chunk_id)
            for other, (sim, chunk_id) in best.items()
            if sim >= MIN_SIMILARITY
        ),
        key=lambda c: (-c[0], str(c[1])),
    )[:limit]
    if not chosen:
        return []
    nodes = {
        n.id: n
        for n in await session.scalars(select(Node).where(Node.id.in_([c[1] for c in chosen])))
    }
    texts = dict(
        (
            await session.execute(
                select(Chunk.id, Chunk.text).where(Chunk.id.in_([c[2] for c in chosen]))
            )
        ).all()
    )
    result = []
    for similarity, other, chunk_id in chosen:
        found = nodes[other]
        summary = found.metadata_.get("summary")
        text = summary if isinstance(summary, str) and summary.strip() else texts[chunk_id]
        result.append(
            Candidate(
                node_id=other,
                type=found.type,
                title=found.title,
                private=found.private,
                similarity=round(similarity, 4),
                snippet=clip(text, SNIPPET_CHARS),
            )
        )
    return result


@dataclass(frozen=True)
class Verdict:
    """The judge's answer for one candidate."""

    candidate: Candidate
    related: bool
    edge_type: str
    strength: str
    reason: str


async def save_verdicts(
    session: AsyncSession,
    node: Node,
    verdicts: Sequence[Verdict],
    prompt: Mapping[str, str | None],
    job_id: uuid.UUID | None,
) -> list[Edge]:
    """Record every verdict and turn the best related ones into suggested edges. Pairs that
    gained an edge or a verdict meanwhile (another job, a device's manual link) are skipped.
    Returns the edges made."""
    already = await _already_paired(session, node.id)
    made_before = await session.scalar(
        select(func.count())
        .select_from(LinkSuggestion)
        .where(LinkSuggestion.node_id == node.id, LinkSuggestion.edge_id.is_not(None))
    )
    room = max(0, MAX_SUGGESTIONS - (made_before or 0))
    live = {
        n.id: n
        for n in await session.scalars(
            select(Node).where(Node.id.in_([v.candidate.node_id for v in verdicts]))
        )
        if suggestable(n)
    }

    scored = []
    for verdict in verdicts:
        other = verdict.candidate
        if other.node_id in already or other.node_id not in live:
            continue
        value = (
            score(other.similarity, verdict.strength, (node.type, other.type))
            if verdict.related
            else None
        )
        scored.append((verdict, value))
    winners = {
        id(v)
        for v, value in sorted(
            (pair for pair in scored if pair[1] is not None and pair[1] >= MIN_SCORE),
            key=lambda pair: -(pair[1] or 0.0),
        )[:room]
    }

    stamp = now()
    edges: list[Edge] = []
    for verdict, value in scored:
        other = verdict.candidate
        edge_id = None
        if id(verdict) in winners:
            # "extends" means the neighbour builds on this node (how the judge reads it).
            src, dst = (
                (other.node_id, node.id)
                if verdict.edge_type == "extends"
                else (node.id, other.node_id)
            )
            edge = Edge(
                id=suggestion_edge_id(src, dst, verdict.edge_type),
                created_at=stamp,
                updated_at=stamp,
                origin_device=LAPTOP,
                src=src,
                dst=dst,
                type=verdict.edge_type,
                status="suggested",
                reason=verdict.reason,
                score=round(value or 0.0, 4),
                expires_at=stamp + FADE_AFTER,
            )
            session.add(edge)
            edges.append(edge)
            edge_id = edge.id
        await session.execute(
            insert(LinkSuggestion)
            .values(
                node_id=node.id,
                candidate_id=other.node_id,
                pair_type=pair_type(node.type, other.type),
                similarity=other.similarity,
                related=verdict.related,
                edge_type=verdict.edge_type,
                strength=verdict.strength,
                reason=verdict.reason,
                score=None if value is None else round(value, 4),
                edge_id=edge_id,
                job_id=job_id,
                prompt_name=prompt["prompt_name"] or "",
                prompt_version=prompt["prompt_version"] or "",
                model=prompt["model"] or "",
            )
            .on_conflict_do_nothing()
        )
        await session.flush()
    return edges


# ---------------------------------------------------------------- stats


@dataclass(frozen=True)
class StatsRow:
    pair_type: str
    prompt_name: str
    prompt_version: str
    model: str
    judged: int
    related: int
    suggested: int
    kept: int
    dismissed: int
    faded: int  # untouched past expires_at
    waiting: int  # untouched, still showing
    removed: int  # kept or suggested, then unlinked

    @property
    def keep_rate(self) -> float | None:
        """Kept out of kept + dismissed; None until something was decided."""
        decided = self.kept + self.dismissed
        return None if decided == 0 else self.kept / decided

    def as_json(self) -> dict[str, Any]:
        return {**self.__dict__, "keep_rate": self.keep_rate}


async def stats(session: AsyncSession) -> list[StatsRow]:
    """Keep/dismiss per pair type, prompt version and model, newest prompt first."""
    live = Edge.deleted_at.is_(None)
    untouched = and_(live, Edge.status == "suggested")
    faded = and_(untouched, Edge.expires_at <= func.now())
    showing = and_(untouched, or_(Edge.expires_at.is_(None), Edge.expires_at > func.now()))
    counted = [
        func.count().label("judged"),
        func.count().filter(LinkSuggestion.related).label("related"),
        func.count(Edge.id).label("suggested"),
        func.count().filter(live, Edge.status == "kept").label("kept"),
        func.count().filter(live, Edge.status == "dismissed").label("dismissed"),
        func.count().filter(faded).label("faded"),
        func.count().filter(showing).label("waiting"),
        func.count().filter(Edge.deleted_at.is_not(None)).label("removed"),
    ]
    keys = (
        LinkSuggestion.pair_type,
        LinkSuggestion.prompt_name,
        LinkSuggestion.prompt_version,
        LinkSuggestion.model,
    )
    rows = await session.execute(
        select(*keys, *counted)
        .outerjoin(Edge, Edge.id == LinkSuggestion.edge_id)
        .group_by(*keys)
        .order_by(
            LinkSuggestion.prompt_name,
            LinkSuggestion.prompt_version.desc(),
            LinkSuggestion.model,
            func.count(Edge.id).desc(),
            LinkSuggestion.pair_type,
        )
    )
    return [StatsRow(**row._asdict()) for row in rows]
