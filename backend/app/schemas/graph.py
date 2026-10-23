"""API schemas for the local graph (P2-06, SCREENS §4)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.edges import EdgeOut


class GraphNode(BaseModel):
    """What the graph draws for a node; the page itself loads the body."""

    id: uuid.UUID
    type: str
    title: str
    area_id: uuid.UUID | None
    status: str
    created_at: datetime
    summary: str | None  # nodes.metadata.summary, once P2-08 writes it


class SecondHop(GraphNode):
    via: list[uuid.UUID]  # the labelled neighbours it's reached through


class LocalGraphOut(BaseModel):
    center: GraphNode
    first: list[GraphNode]  # labelled 1-hop neighbours, in display order
    suggested: list[uuid.UUID]  # which of `first` are suggestions (12 o'clock)
    more: int  # neighbours beyond the cap: "+n more"
    second: list[SecondHop]  # faint 2-hop nodes (hops=2)
    edges: list[EdgeOut]  # every edge between the nodes shown
