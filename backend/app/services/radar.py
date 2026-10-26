"""The research radar's records (P2-13, ARCHITECTURE §8, DATA_MODEL "Edges", D-079).

A research match needs no table of its own (D-068): the paper is a `source` node with
`status = 'suggested'` and `metadata.radar`, and the match is a `suggested` edge from the
paper to the idea, with the judge's reason. Keep makes the node `active` and the edge
`kept`; Dismiss makes the edge `dismissed`, so that paper never comes back for that idea.

- **Papers** (`store_papers`): one node per paper, its id a uuid5 of its arXiv id, else
  its DOI, else its Semantic Scholar id, so finding it again (from either source, or for
  another idea) reuses it. A paper already in the brain as your own capture is left out.
  Its abstract is its one content chunk, embedded like any other.
- **Candidates** (`candidates`): radar papers found for the idea, by cosine similarity
  between the idea's research-form chunk and the abstract, at or above MIN_SIMILARITY,
  never a pair that was judged or linked before; the best few go to the judge.
- **Matches** (`save_matches`): every verdict is a `link_suggestions` row (P2-11, so the
  quality page counts radar matches too, under `radar_judge`); the best related one, at
  most MATCHES_PER_RUN per idea, becomes the suggested edge.
- **Status and matches** for the API, and the nightly schedule's memory, in
  `settings["radar"]`.

Nothing here calls a model or the network: the worker's `radar_fetch` and `radar_match`
jobs do.
"""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Edge, Job, LinkSuggestion, Node, RadarQuery, Setting
from app.models.jobs import PRIORITY_BACKGROUND, PRIORITY_POST_SYNC
from app.radar.sources import Paper
from app.services import jobs as queue
from app.services import suggestions
from app.services.wikilinks import LAPTOP

SETTING = "radar"
FIRST_RUN_DAYS = 30
PAPERS_PER_QUERY = 5  # per source (the owner's choice: a quiet feed)
MIN_SIMILARITY = 0.6
MAX_JUDGED = 5  # per idea per run
MATCHES_PER_RUN = 1  # new matches per idea per night
PAPER_NAMESPACE = uuid.UUID("2b4f7c1e-6d0a-4f0e-8c55-3e1a9d7b6f20")


def paper_key(paper: Paper) -> str:
    if paper.arxiv_id:
        return f"arxiv:{paper.arxiv_id}"
    if paper.doi:
        return f"doi:{paper.doi.lower()}"
    return f"s2:{paper.s2_id}"


def paper_node_id(paper: Paper) -> uuid.UUID:
    return uuid.uuid5(PAPER_NAMESPACE, paper_key(paper))


def is_radar_paper(node: Node) -> bool:
    return node.type == "source" and "radar" in node.metadata_


# ---------------------------------------------------------------- queries and papers


async def active_queries(session: AsyncSession) -> list[RadarQuery]:
    """Active queries of live ideas, oldest run first."""
    return list(
        await session.scalars(
            select(RadarQuery)
            .join(Node, Node.id == RadarQuery.idea_node_id)
            .where(
                RadarQuery.active,
                Node.deleted_at.is_(None),
                Node.type == "idea",
                Node.status == "active",
            )
            .order_by(RadarQuery.last_run_at.nulls_first(), RadarQuery.created_at)
        )
    )


async def _existing(session: AsyncSession, paper: Paper) -> Node | None:
    """The paper's node if Spark has it: the radar's own, or one you saved yourself."""
    found = await session.get(Node, paper_node_id(paper))
    if found is not None:
        return found
    same = []
    if paper.arxiv_id:
        same.append(Node.metadata_["arxiv_id"].astext == paper.arxiv_id)
    if paper.doi:
        same.append(func.lower(Node.metadata_["doi"].astext) == paper.doi.lower())
    if paper.s2_id:
        same.append(Node.metadata_["s2_id"].astext == paper.s2_id)
    if not same:
        return None
    return await session.scalar(
        select(Node).where(Node.deleted_at.is_(None), or_(*same)).order_by(Node.created_at).limit(1)
    )


async def store_papers(
    session: AsyncSession,
    papers: Sequence[Paper],
    query: RadarQuery,
    now: datetime,
) -> int:
    """Save the papers a query found as suggested sources. Returns how many were new."""
    new = 0
    for paper in papers:
        node = await _existing(session, paper)
        if node is not None:
            if is_radar_paper(node) and node.deleted_at is None:
                radar = dict(node.metadata_["radar"])
                ideas = list(dict.fromkeys([*radar.get("ideas", []), str(query.idea_node_id)]))
                queries = list(dict.fromkeys([*radar.get("queries", []), str(query.id)]))
                if ideas != radar.get("ideas") or queries != radar.get("queries"):
                    node.metadata_ = node.metadata_ | {
                        "radar": radar | {"ideas": ideas, "queries": queries}
                    }
            continue  # your own capture, or already found: nothing new
        node = Node(
            id=paper_node_id(paper),
            created_at=now,
            updated_at=now,
            origin_device=LAPTOP,
            type="source",
            title=paper.title,
            source_url=paper.url,
            status="suggested",
            metadata_={
                "kind": "paper",
                "processed": True,  # the abstract is its text; nothing to fetch
                "site": "arXiv" if paper.arxiv_id else "Semantic Scholar",
                "authors": paper.authors,
                "published_at": paper.published,
                "year": paper.year,
                "abstract": paper.abstract,
                **{k: v for k, v in (("arxiv_id", paper.arxiv_id), ("doi", paper.doi),
                                      ("s2_id", paper.s2_id), ("pdf_url", paper.pdf_url)) if v},
                "radar": {
                    "source": paper.source,
                    "found_at": now.isoformat(),
                    "ideas": [str(query.idea_node_id)],
                    "queries": [str(query.id)],
                },
            },
        )  # fmt: skip
        session.add(node)
        await session.flush()
        session.add(
            Chunk(
                node_id=node.id,
                kind="content",
                seq=0,
                text=paper.abstract,
                token_count=max(1, len(paper.abstract) // 4),
            )
        )
        await queue.enqueue(
            session,
            queue.JobSpec(
                "embed_node", {"node_id": str(node.id)}, PRIORITY_POST_SYNC, f"embed_node:{node.id}"
            ),
        )
        new += 1
    await session.flush()
    return new


def match_job(idea_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "radar_match", {"node_id": str(idea_id)}, PRIORITY_BACKGROUND, f"radar_match:{idea_id}"
    )


def fetch_job(trigger: str, priority: int = PRIORITY_BACKGROUND) -> queue.JobSpec:
    return queue.JobSpec("radar_fetch", {"trigger": trigger}, priority, "radar_fetch")


# ---------------------------------------------------------------- matching


@dataclass(frozen=True)
class Candidate:
    node_id: uuid.UUID
    title: str
    year: int | None
    abstract: str
    similarity: float


async def form_vector(session: AsyncSession, idea: Node, model: str) -> list[float] | None:
    vector = await session.scalar(
        select(Chunk.embedding).where(
            Chunk.node_id == idea.id,
            Chunk.kind == "research_form",
            Chunk.embedding.is_not(None),
            Chunk.embedding_model == model,
        )
    )
    return None if vector is None else list(vector)


async def candidates(
    session: AsyncSession, idea: Node, model: str, *, limit: int = MAX_JUDGED
) -> list[Candidate]:
    """Radar papers found for this idea, closest to its research form first."""
    vector = await form_vector(session, idea, model)
    if vector is None:
        return []
    paired = select(LinkSuggestion.id).where(
        or_(
            (LinkSuggestion.node_id == idea.id) & (LinkSuggestion.candidate_id == Node.id),
            (LinkSuggestion.candidate_id == idea.id) & (LinkSuggestion.node_id == Node.id),
        )
    )
    linked = select(Edge.id).where(
        or_(
            (Edge.src == Node.id) & (Edge.dst == idea.id),
            (Edge.dst == Node.id) & (Edge.src == idea.id),
        )
    )
    similarity = (1 - Chunk.embedding.cosine_distance(vector)).label("similarity")
    rows = await session.execute(
        select(Node, similarity)
        .join(Chunk, Chunk.node_id == Node.id)
        .where(
            Node.deleted_at.is_(None),
            Node.status == "suggested",
            Node.type == "source",
            Node.metadata_["radar"]["ideas"].contains([str(idea.id)]),
            Chunk.kind == "content",
            Chunk.embedding.is_not(None),
            Chunk.embedding_model == model,
            ~paired.exists(),
            ~linked.exists(),
        )
        .order_by(similarity.desc(), Node.id)
    )
    found: dict[uuid.UUID, Candidate] = {}
    for node, value in rows:
        if float(value) >= MIN_SIMILARITY and node.id not in found:
            found[node.id] = Candidate(
                node_id=node.id,
                title=node.title,
                year=node.metadata_.get("year"),
                abstract=str(node.metadata_.get("abstract") or ""),
                similarity=round(float(value), 4),
            )
    return list(found.values())[:limit]


@dataclass(frozen=True)
class Verdict:
    candidate: Candidate
    related: bool
    strength: str
    reason: str


async def save_matches(
    session: AsyncSession,
    idea: Node,
    verdicts: Sequence[Verdict],
    prompt: Mapping[str, str | None],
    job_id: uuid.UUID | None,
    now: datetime | None = None,
) -> list[Edge]:
    """Record every verdict; the best related one(s) become suggested edges paper → idea."""
    now = now or datetime.now(UTC)
    scored = []
    for verdict in verdicts:
        paper = await session.get(Node, verdict.candidate.node_id)
        if paper is None or paper.deleted_at is not None or paper.status != "suggested":
            continue
        already = await session.scalar(
            select(Edge.id).where(
                or_(
                    (Edge.src == paper.id) & (Edge.dst == idea.id),
                    (Edge.dst == paper.id) & (Edge.src == idea.id),
                )
            )
        )
        if already is not None:
            continue
        value = (
            suggestions.score(verdict.candidate.similarity, verdict.strength, ("idea", "source"))
            if verdict.related
            else None
        )
        scored.append((verdict, paper, value))
    best = sorted(
        (s for s in scored if s[2] is not None and s[2] >= suggestions.MIN_SCORE),
        key=lambda s: -(s[2] or 0.0),
    )[:MATCHES_PER_RUN]
    winners = {id(s[0]) for s in best}

    edges = []
    for verdict, paper, value in scored:
        edge_id = None
        if id(verdict) in winners:
            edge = Edge(
                id=suggestions.suggestion_edge_id(paper.id, idea.id, "relates_to"),
                created_at=now,
                updated_at=now,
                origin_device=LAPTOP,
                src=paper.id,
                dst=idea.id,
                type="relates_to",
                status="suggested",
                reason=verdict.reason,
                score=round(value or 0.0, 4),
                expires_at=now + suggestions.FADE_AFTER,
            )
            session.add(edge)
            edges.append(edge)
            edge_id = edge.id
            radar = dict(paper.metadata_["radar"])
            paper.metadata_ = paper.metadata_ | {"radar": radar | {"matched_at": now.isoformat()}}
        await session.execute(
            insert(LinkSuggestion)
            .values(
                node_id=idea.id,
                candidate_id=paper.id,
                pair_type="idea-source",
                similarity=verdict.candidate.similarity,
                related=verdict.related,
                edge_type="relates_to",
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


# ---------------------------------------------------------------- the schedule's memory


async def read_state(session: AsyncSession) -> dict[str, Any]:
    row = await session.get(Setting, SETTING)
    return dict(row.value) if row is not None and isinstance(row.value, dict) else {}


async def write_state(session: AsyncSession, **values: Any) -> None:
    row = await session.get(Setting, SETTING)
    if row is None:
        session.add(Setting(key=SETTING, value=values))
    else:
        row.value = dict(row.value or {}) | values
    await session.flush()


def parse_time(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if isinstance(value, str) else None


async def start_run(session: AsyncSession, trigger: str, priority: int) -> uuid.UUID | None:
    """Queue a radar run (if one isn't already waiting) and remember when it was asked for,
    so a run that fails isn't asked for again until the next night."""
    job_id = await queue.enqueue(session, fetch_job(trigger, priority))
    await write_state(session, queued_at=datetime.now(UTC).isoformat())
    return job_id


# ---------------------------------------------------------------- what the API shows


async def running(session: AsyncSession) -> bool:
    found = await session.scalar(
        select(Job.id)
        .where(
            Job.kind.in_(("radar_fetch", "radar_match")),
            Job.status.in_(("queued", "running")),
        )
        .limit(1)
    )
    return found is not None


def _match_status(edge: Edge, now: datetime) -> str | None:
    if edge.status == "kept":
        return "kept"
    if edge.status == "dismissed":
        return "dismissed"
    if edge.status == "suggested" and (edge.expires_at is None or edge.expires_at > now):
        return "new"
    return None  # faded


@dataclass(frozen=True)
class Match:
    edge: Edge
    paper: Node
    idea: Node
    status: str

    def as_json(self) -> dict[str, Any]:
        meta, radar = self.paper.metadata_, self.paper.metadata_.get("radar", {})
        return {
            "id": str(self.edge.id),
            "paper_id": str(self.paper.id),
            "title": self.paper.title,
            "authors": meta.get("authors", []),
            "year": meta.get("year"),
            "source": radar.get("source", "arxiv"),
            "url": self.paper.source_url,
            "pdf_url": meta.get("pdf_url"),
            "idea_id": str(self.idea.id),
            "idea_title": self.idea.title,
            "reason": self.edge.reason or "",
            "found_at": radar.get("found_at") or self.edge.created_at.isoformat(),
            "status": self.status,
        }


async def matches(
    session: AsyncSession,
    *,
    status: str | None = None,
    idea_id: uuid.UUID | None = None,
    limit: int = 100,
) -> list[Match]:
    """Research matches newest first (SCREENS §5.1): new, kept or dismissed."""
    paper, idea = Node.__table__.alias("paper"), Node.__table__.alias("idea")
    query = (
        select(Edge, paper.c.id, idea.c.id)
        .join(paper, paper.c.id == Edge.src)
        .join(idea, idea.c.id == Edge.dst)
        .where(
            Edge.deleted_at.is_(None),
            paper.c.deleted_at.is_(None),
            idea.c.deleted_at.is_(None),
            paper.c.type == "source",
            idea.c.type == "idea",
            paper.c.metadata.has_key("radar"),
            Edge.status.in_(("suggested", "kept", "dismissed")),
        )
        .order_by(Edge.created_at.desc(), Edge.id)
    )
    if idea_id is not None:
        query = query.where(idea.c.id == idea_id)
    now = datetime.now(UTC)
    found = []
    for edge, paper_id, idea_id_ in await session.execute(query):
        state = _match_status(edge, now)
        if state is None or (status is not None and state != status):
            continue
        paper_node, idea_node = await session.get(Node, paper_id), await session.get(Node, idea_id_)
        if paper_node is not None and idea_node is not None:
            found.append(Match(edge, paper_node, idea_node, state))
        if len(found) == limit:
            break
    return found


async def status(session: AsyncSession) -> dict[str, Any]:
    """For Settings: when it last ran, what it found, whether it's running now."""
    state = await read_state(session)
    last = parse_time(state.get("last_run_at"))
    new_matches = 0
    if last is not None:
        new_matches = len(
            [
                m
                for m in await matches(session, status="new")
                if m.edge.created_at >= last - timedelta(minutes=1)
            ]
        )
    has_queries = bool(await active_queries(session))
    return {
        "last_run_at": state.get("last_run_at"),
        "trigger": state.get("trigger"),
        "papers_new": state.get("papers_new"),
        "queries": state.get("queries"),
        "semantic_scholar": state.get("semantic_scholar"),
        "new_matches": new_matches,
        "running": await running(session),
        "has_queries": has_queries,
    }
