"""Distill to brain (P2-20, SCREENS §9.4, D-086): what a journal entry leaves in the brain.

One path, online or offline (D-023): the device records a `distill_requested` event, it
syncs, and the `distill_journal` job writes 0–5 **proposals**. Each is a suggested note or
idea (`status: suggested`, `metadata.distill`), linked to the entry by a suggested
`derived_from` edge and to at most two existing items by suggested `relates_to` edges.
They sync to the phone like the radar's papers (D-082), so Keep, Edit and Drop work
offline:

- **Keep:** the node becomes `active` (with any edits) and its edges `kept`; it's then
  ingested like any capture. Kept notes aren't private (the owner's choice).
- **Drop:** the node is archived and its edges dismissed.
- **Undo of Keep** puts it back as a proposal; sync accepts that for distill proposals.

The entry's `metadata.distill` (server-owned) says the request was answered: the event,
when, and how many proposals, so "Nothing new to keep" can be told from "still waiting".
Only short proposals enter the graph, never the entry's text.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Edge, Node
from app.services.suggestions import clip

NAMESPACE = uuid.UUID("9a3e6c1f-2b7d-4e58-8f0a-c4d1e7b25a96")
LAPTOP = "laptop"
NEIGHBOURS = 8
LINK_TYPES = ("note", "idea", "source", "topic")
MIN_SIMILARITY = 0.45
SNIPPET_CHARS = 160


def proposal_id(event_id: uuid.UUID, n: int) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{event_id}/{n}")


def edge_id(src: uuid.UUID, dst: uuid.UUID, edge_type: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{src}/{dst}/{edge_type}")


def is_proposal(node: Node) -> bool:
    return "distill" in node.metadata_ and node.type in ("note", "idea")


@dataclass(frozen=True)
class Neighbour:
    node_id: uuid.UUID
    type: str
    title: str
    snippet: str


async def neighbours(
    session: AsyncSession,
    vector: list[float],
    model: str,
    *,
    skip: set[uuid.UUID],
    limit: int = NEIGHBOURS,
) -> list[Neighbour]:
    """The live notes, ideas, papers and topics closest to the vector, by their best chunk."""
    distance = Chunk.embedding.cosine_distance(vector)
    rows = await session.execute(
        select(Chunk.node_id, Chunk.text, (1 - distance).label("similarity"))
        .join(Node, Node.id == Chunk.node_id)
        .where(
            Chunk.embedding.is_not(None),
            Chunk.embedding_model == model,
            Node.deleted_at.is_(None),
            Node.status == "active",
            Node.type.in_(LINK_TYPES),
        )
        .order_by(distance, Chunk.id)
        .limit(limit * 5)
    )
    best: dict[uuid.UUID, str] = {}
    for node_id, text, similarity in rows:
        if node_id not in skip and node_id not in best and similarity >= MIN_SIMILARITY:
            best[node_id] = text
        if len(best) == limit:
            break
    if not best:
        return []
    nodes = {n.id: n for n in await session.scalars(select(Node).where(Node.id.in_(best)))}
    out = []
    for node_id, text in best.items():
        node = nodes[node_id]
        summary = node.metadata_.get("summary")
        snippet = summary if isinstance(summary, str) and summary.strip() else text
        out.append(Neighbour(node_id, node.type, node.title, clip(snippet, SNIPPET_CHARS)))
    return out


async def proposed_titles(session: AsyncSession, entry_id: uuid.UUID) -> list[str]:
    """Titles already proposed from this entry (kept, dropped or waiting), not to repeat."""
    rows = await session.scalars(
        select(Node.title)
        .join(Edge, Edge.src == Node.id)
        .where(Edge.dst == entry_id, Edge.type == "derived_from", Node.deleted_at.is_(None))
        .where(Node.metadata_.has_key("distill"))
    )
    return list(rows)


@dataclass(frozen=True)
class Proposed:
    type: str
    title: str
    body: str
    links: Sequence[uuid.UUID]


def _edge(src: uuid.UUID, dst: uuid.UUID, edge_type: str, now: datetime) -> Edge:
    return Edge(
        id=edge_id(src, dst, edge_type),
        created_at=now,
        updated_at=now,
        origin_device=LAPTOP,
        src=src,
        dst=dst,
        type=edge_type,
        status="suggested",
    )


async def save(
    session: AsyncSession,
    entry: Node,
    event_id: uuid.UUID,
    proposals: Sequence[Proposed],
    now: datetime,
    prompt: dict[str, Any] | None = None,
) -> list[uuid.UUID]:
    """Write the proposals and mark the request answered. Returns the proposals' ids."""
    ids = []
    for n, proposed in enumerate(proposals):
        node = Node(
            id=proposal_id(event_id, n),
            created_at=now,
            updated_at=now,
            origin_device=LAPTOP,
            type=proposed.type,
            title=proposed.title,
            body=proposed.body,
            private=False,  # kept from the journal into the brain (the owner's choice)
            status="suggested",
            metadata_={
                "processed": False,  # read once it's kept
                "distill": {"entry_id": str(entry.id), "event_id": str(event_id)}
                | ({"prompt": prompt} if prompt else {}),
            },
        )
        session.add(node)
        await session.flush()
        session.add(_edge(node.id, entry.id, "derived_from", now))
        for other in dict.fromkeys(proposed.links):
            session.add(_edge(node.id, other, "relates_to", now))
        ids.append(node.id)
    entry.metadata_ = entry.metadata_ | {
        "distill": {"event_id": str(event_id), "at": now.isoformat(), "proposals": len(ids)}
    }  # server-owned; updated_at stays the person's
    await session.flush()
    return ids


def answered(entry: Node, event_id: uuid.UUID) -> bool:
    return str((entry.metadata_.get("distill") or {}).get("event_id")) == str(event_id)
