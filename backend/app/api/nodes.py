"""Nodes (P1-07): thoughts and links as unprocessed captures. Rules live in app.services."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.nodes import CaptureType, NodeCreate, NodeOut, NodePatch, NodeStatus
from app.services import nodes as service

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.get("")
async def list_nodes(
    session: Session,
    type: CaptureType | None = None,
    area_id: uuid.UUID | None = None,
    status: NodeStatus = "active",
    limit: Annotated[int, Query(ge=1, le=1000)] = 200,
) -> list[NodeOut]:
    """Newest first."""
    nodes = await service.list_nodes(
        session, node_type=type, area_id=area_id, status=status, limit=limit
    )
    return [NodeOut.from_node(node) for node in nodes]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_node(body: NodeCreate, session: Session) -> NodeOut:
    """Capture a thought (note or idea) or a link. Stored unprocessed; nothing is fetched."""
    node = await service.create_node(session, body)
    await session.commit()
    return NodeOut.from_node(node)


@router.get("/{node_id}")
async def get_node(node_id: uuid.UUID, session: Session) -> NodeOut:
    return NodeOut.from_node(await service.get_node(session, node_id))


@router.patch("/{node_id}")
async def update_node(node_id: uuid.UUID, patch: NodePatch, session: Session) -> NodeOut:
    node = await service.update_node(session, node_id, patch)
    await session.commit()
    return NodeOut.from_node(node)


@router.delete("/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_node(node_id: uuid.UUID, session: Session) -> Response:
    """Tombstone (deleted_at)."""
    await service.delete_node(session, node_id)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
