"""The local graph around one node (P2-06, SCREENS §4.2, D-066, D-072).

Returns what the Brain graph draws "Around this": the centre, at most 12 labelled 1-hop
neighbours (then a "+n more" count), and with hops=2 at most 16 faint 2-hop nodes.

- Live suggestions come first: up to 3, best score first (they take the 12 o'clock slots);
  any further suggestions queue after the linked neighbours.
- Then linked neighbours: kept links before other links, each most recent first.
- 2-hop nodes are reached through the labelled 1-hop nodes by linked edges only,
  most recent first.
- Hidden: deleted and archived nodes, dismissed and expired suggestions, and radar papers
  (suggested nodes) unless they're a suggestion for the centre itself.
- Filters (types, area, created since) apply to 1-hop and 2-hop nodes; the centre always
  shows.

Personal scale (D-010): a handful of queries over edges, no recursive SQL needed.
"""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Edge, Node
from app.services.common import get_live

LABELLED_CAP = 12
SUGGESTED_CAP = 3
SECOND_HOP_CAP = 16
LINKED = ("manual", "kept")


@dataclass(frozen=True)
class Filters:
    types: Collection[str] | None = None
    area_id: uuid.UUID | None = None
    since: datetime | None = None

    def allow(self, node: Node) -> bool:
        if self.types and node.type not in self.types:
            return False
        if self.area_id is not None and node.area_id != self.area_id:
            return False
        return self.since is None or node.created_at >= self.since


@dataclass
class LocalGraph:
    center: Node
    first: list[Node] = field(default_factory=list)  # labelled 1-hop, in display order
    suggested: set[uuid.UUID] = field(default_factory=set)  # which of `first` are suggestions
    more: int = 0  # 1-hop neighbours beyond the cap ("+n more")
    second: list[Node] = field(default_factory=list)
    via: dict[uuid.UUID, list[uuid.UUID]] = field(default_factory=dict)  # 2-hop → 1-hop ids
    edges: list[Edge] = field(default_factory=list)  # every edge between shown nodes


def _visible_edge(now: datetime) -> list[ColumnElement[bool]]:
    return [
        Edge.deleted_at.is_(None),
        Edge.status != "dismissed",
        or_(Edge.status != "suggested", Edge.expires_at.is_(None), Edge.expires_at > now),
    ]


async def _edges_touching(
    session: AsyncSession, ids: Collection[uuid.UUID], now: datetime
) -> Sequence[Edge]:
    if not ids:
        return []
    return (
        await session.scalars(
            select(Edge)
            .where(or_(Edge.src.in_(ids), Edge.dst.in_(ids)), *_visible_edge(now))
            .order_by(Edge.updated_at.desc())
        )
    ).all()


async def _nodes(session: AsyncSession, ids: Collection[uuid.UUID]) -> dict[uuid.UUID, Node]:
    if not ids:
        return {}
    rows = await session.scalars(
        select(Node).where(Node.id.in_(ids), Node.deleted_at.is_(None), Node.status != "archived")
    )
    # A goal still being talked through isn't in the graph yet (P3-04, D-102).
    return {node.id: node for node in rows if not is_draft_goal(node)}


def is_draft_goal(node: Node) -> bool:
    return node.type == "goal" and bool((node.metadata_ or {}).get("draft"))


def _other(edge: Edge, node_id: uuid.UUID) -> uuid.UUID:
    return edge.dst if edge.src == node_id else edge.src


async def local_graph(
    session: AsyncSession,
    node_id: uuid.UUID,
    *,
    hops: int = 1,
    filters: Filters | None = None,
    now: datetime | None = None,
) -> LocalGraph:
    filters = filters or Filters()
    now = now or datetime.now(UTC)
    center = await get_live(session, Node, node_id)
    graph = LocalGraph(center=center)

    around = await _edges_touching(session, [node_id], now)
    nodes = await _nodes(session, {_other(e, node_id) for e in around})

    # One entry per neighbour: its most important edge decides its place.
    suggestions: dict[uuid.UUID, Edge] = {}
    linked: dict[uuid.UUID, Edge] = {}
    for edge in around:
        other = _other(edge, node_id)
        node = nodes.get(other)
        if node is None or not filters.allow(node):
            continue
        if edge.status == "suggested":
            suggestions.setdefault(other, edge)
        elif node.status != "suggested":  # an unkept paper shows only as a suggestion
            linked.setdefault(other, edge)
    for other in linked:
        suggestions.pop(other, None)  # already linked: the suggestion adds nothing

    by_score = sorted(suggestions, key=lambda other: -(suggestions[other].score or 0.0))
    ranked = [
        other
        for other, _ in sorted(
            linked.items(),
            key=lambda kv: (kv[1].status != "kept", -kv[1].updated_at.timestamp()),
        )
    ]
    # The best suggestions first, then linked neighbours, then any further suggestions.
    order = by_score[:SUGGESTED_CAP] + ranked + by_score[SUGGESTED_CAP:]
    graph.first = [nodes[i] for i in order[:LABELLED_CAP]]
    graph.more = len(order) - len(graph.first)
    graph.suggested = set(suggestions) & {n.id for n in graph.first}
    shown = {node_id} | {n.id for n in graph.first}

    if hops >= 2 and graph.first:
        firsts = [n.id for n in graph.first if n.id not in graph.suggested]
        beyond = [
            e
            for e in await _edges_touching(session, firsts, now)
            if e.status in LINKED or e.type == "mentions"
        ]
        candidates = {
            other
            for e in beyond
            for one in (e.src, e.dst)
            if one in firsts and (other := _other(e, one)) not in shown
        }
        second_nodes = await _nodes(session, candidates)
        for edge in beyond:  # newest first
            for one in (edge.src, edge.dst):
                other = _other(edge, one)
                node = second_nodes.get(other)
                if one not in firsts or node is None or other in shown:
                    continue
                if node.status == "suggested" or not filters.allow(node):
                    continue
                if other not in graph.via and len(graph.second) >= SECOND_HOP_CAP:
                    continue
                if other not in graph.via:
                    graph.second.append(node)
                    graph.via[other] = []
                if one not in graph.via[other]:
                    graph.via[other].append(one)
        shown |= {n.id for n in graph.second}

    graph.edges = [
        e
        for e in await _edges_touching(session, shown, now)
        if e.src in shown and e.dst in shown and _keeps(e, graph)
    ]
    return graph


def _keeps(edge: Edge, graph: LocalGraph) -> bool:
    """Suggested edges show only between the centre and its suggestions."""
    if edge.status != "suggested":
        return True
    ends = {edge.src, edge.dst}
    return graph.center.id in ends and bool(ends & graph.suggested)
