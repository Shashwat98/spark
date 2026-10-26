"""Edges: links between nodes (P2-06, D-068, D-072). Shared by the REST API and sync.

- Devices make `manual` links, keep or dismiss the laptop's suggestions, and put a
  suggestion back (Undo). They can't create a suggestion or turn their own link into one.
- A link's ends and type never change, and a node can't link to itself.
- `mentions` come from [[links]] in a note's body (services/wikilinks.py). A device may
  write one only with its deterministic id, as `manual`; the REST API doesn't make or
  delete them by hand: editing the text does.
"""

import uuid
from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Edge, Node
from app.schemas.edges import EdgeCreate, EdgePatch
from app.services.common import get_live, insert, now, stamps
from app.services.errors import Invalid
from app.services.wikilinks import mention_edge_id

MENTIONS_ARE_TEXT = "Mentions come from [[links]] in a note’s text; edit the text instead."


def check_edge(
    edge_id: uuid.UUID,
    src: uuid.UUID,
    dst: uuid.UUID,
    edge_type: str,
    status: str,
    existing: Edge | None,
) -> None:
    """The rules every device-written edge follows (REST and sync)."""
    if src == dst:
        raise Invalid("A note can't link to itself.")
    if existing is not None and (existing.src, existing.dst, existing.type) != (
        src,
        dst,
        edge_type,
    ):
        raise Invalid("A link's ends and type can't change; make a new link instead.")
    if edge_type == "mentions" and (edge_id != mention_edge_id(src, dst) or status != "manual"):
        raise Invalid(MENTIONS_ARE_TEXT)
    # A device may put a suggestion back (Undo of Keep or Dismiss), but can't turn its own
    # link into one. Suggestions are the laptop's and always carry a reason.
    if status == "suggested" and (existing is None or existing.reason is None):
        raise Invalid("Only the laptop suggests links.")


async def _check_nodes(session: AsyncSession, *node_ids: uuid.UUID) -> None:
    for node_id in node_ids:
        node = await session.get(Node, node_id)
        if node is None or node.deleted_at is not None:
            raise Invalid(f"Node {node_id} doesn't exist.")


async def list_edges(
    session: AsyncSession,
    *,
    node_id: uuid.UUID | None = None,
    src: uuid.UUID | None = None,
    dst: uuid.UUID | None = None,
    edge_type: str | None = None,
    status: str | None = None,
    limit: int = 500,
) -> Sequence[Edge]:
    """Live edges, newest first. `node_id` matches either end; `dst` gives backlinks."""
    query = select(Edge).where(Edge.deleted_at.is_(None))
    if node_id is not None:
        query = query.where(or_(Edge.src == node_id, Edge.dst == node_id))
    if src is not None:
        query = query.where(Edge.src == src)
    if dst is not None:
        query = query.where(Edge.dst == dst)
    if edge_type is not None:
        query = query.where(Edge.type == edge_type)
    if status is not None:
        query = query.where(Edge.status == status)
    return (await session.scalars(query.order_by(Edge.updated_at.desc()).limit(limit))).all()


async def get_edge(session: AsyncSession, edge_id: uuid.UUID) -> Edge:
    return await get_live(session, Edge, edge_id)


async def create_edge(session: AsyncSession, body: EdgeCreate) -> Edge:
    if body.type == "mentions":
        raise Invalid(MENTIONS_ARE_TEXT)
    check_edge(body.id, body.src, body.dst, body.type, "manual", None)
    await _check_nodes(session, body.src, body.dst)
    edge = Edge(**stamps(body), src=body.src, dst=body.dst, type=body.type, status="manual")
    await insert(session, edge)
    return edge


async def set_status(
    session: AsyncSession, edge_id: uuid.UUID, status: str, patch: EdgePatch | None = None
) -> Edge:
    edge = await get_live(session, Edge, edge_id)
    if edge.status == status:
        return edge  # keeping a kept link again changes nothing
    if status in ("kept", "dismissed") and edge.status not in ("suggested", "kept", "dismissed"):
        raise Invalid("Only a suggested link can be kept or dismissed.")
    check_edge(edge.id, edge.src, edge.dst, edge.type, status, edge)
    edge.status = status
    edge.updated_at = (patch.updated_at if patch else None) or now()
    await session.flush()
    # Keep/dismiss isn't counted here: services/suggestions.stats reads every edge's
    # current status, so changes from devices (sync) and Undo count the same way (D-077).
    return edge


async def update_edge(session: AsyncSession, edge_id: uuid.UUID, patch: EdgePatch) -> Edge:
    if patch.status is None:
        return await get_live(session, Edge, edge_id)
    return await set_status(session, edge_id, patch.status, patch)


async def delete_edge(session: AsyncSession, edge_id: uuid.UUID) -> None:
    edge = await get_live(session, Edge, edge_id)
    if edge.type == "mentions":
        raise Invalid(MENTIONS_ARE_TEXT)
    edge.deleted_at = edge.updated_at = now()
    await session.flush()
