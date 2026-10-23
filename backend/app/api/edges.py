"""Edges and the local graph (P2-06, ARCHITECTURE §3). Rules live in app.services."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.edges import EdgeCreate, EdgeOut, EdgePatch, EdgeStatus, EdgeType
from app.schemas.graph import GraphNode, LocalGraphOut, SecondHop
from app.schemas.nodes import NodeType
from app.services import edges as service
from app.services import graph as graph_service

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/edges", tags=["edges"])
graph = APIRouter(prefix="/graph", tags=["graph"])


def _out(edge: Any) -> EdgeOut:
    return EdgeOut.model_validate(edge)


@router.get("")
async def list_edges(
    session: Session,
    node_id: uuid.UUID | None = None,
    src: uuid.UUID | None = None,
    dst: uuid.UUID | None = None,
    type: EdgeType | None = None,
    status: EdgeStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=2000)] = 500,
) -> list[EdgeOut]:
    """Live edges, newest first. `node_id` matches either end; `dst=` lists backlinks."""
    found = await service.list_edges(
        session, node_id=node_id, src=src, dst=dst, edge_type=type, status=status, limit=limit
    )
    return [_out(e) for e in found]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_edge(body: EdgeCreate, session: Session) -> EdgeOut:
    """Link two nodes by hand (status manual)."""
    edge = await service.create_edge(session, body)
    await session.commit()
    return _out(edge)


@router.get("/{edge_id}")
async def get_edge(edge_id: uuid.UUID, session: Session) -> EdgeOut:
    return _out(await service.get_edge(session, edge_id))


@router.patch("/{edge_id}")
async def update_edge(edge_id: uuid.UUID, patch: EdgePatch, session: Session) -> EdgeOut:
    """Change the status: kept, dismissed, or back to suggested (Undo)."""
    edge = await service.update_edge(session, edge_id, patch)
    await session.commit()
    return _out(edge)


@router.post("/{edge_id}/keep")
async def keep_edge(edge_id: uuid.UUID, session: Session) -> EdgeOut:
    edge = await service.set_status(session, edge_id, "kept")
    await session.commit()
    return _out(edge)


@router.post("/{edge_id}/dismiss")
async def dismiss_edge(edge_id: uuid.UUID, session: Session) -> EdgeOut:
    """The pair is never suggested again: the dismissed edge stays as that memory."""
    edge = await service.set_status(session, edge_id, "dismissed")
    await session.commit()
    return _out(edge)


@router.delete("/{edge_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_edge(edge_id: uuid.UUID, session: Session) -> Response:
    """Unlink (tombstone). Mentions go by editing the note's text."""
    await service.delete_edge(session, edge_id)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _graph_node(node: Any) -> GraphNode:
    return GraphNode(
        id=node.id,
        type=node.type,
        title=node.title,
        area_id=node.area_id,
        status=node.status,
        created_at=node.created_at,
        summary=node.metadata_.get("summary"),
    )


@graph.get("/local/{node_id}")
async def local_graph(
    node_id: uuid.UUID,
    session: Session,
    hops: Annotated[int, Query(ge=1, le=2)] = 1,
    types: Annotated[list[NodeType] | None, Query()] = None,
    area_id: uuid.UUID | None = None,
    since: datetime | None = None,
) -> LocalGraphOut:
    """ "Around this" (SCREENS §4.2): ≤ 12 labelled neighbours, "+n more", ≤ 16 2-hop nodes."""
    filters = graph_service.Filters(types=types, area_id=area_id, since=since)
    found = await graph_service.local_graph(session, node_id, hops=hops, filters=filters)
    return LocalGraphOut(
        center=_graph_node(found.center),
        first=[_graph_node(n) for n in found.first],
        suggested=[n.id for n in found.first if n.id in found.suggested],
        more=found.more,
        second=[
            SecondHop(**_graph_node(n).model_dump(), via=found.via[n.id]) for n in found.second
        ],
        edges=[_out(e) for e in found.edges],
    )
