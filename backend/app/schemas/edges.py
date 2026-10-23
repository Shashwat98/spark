"""API schemas for edges (links between nodes). The REST API arrives in P2-06."""

import uuid
from datetime import datetime
from typing import Literal

from app.schemas.tracking import SyncableOut

EdgeType = Literal[
    "relates_to", "derived_from", "supports_goal", "part_of", "mentions", "contradicts", "extends"
]
# "suggested" edges are written by the laptop only; a device keeps or dismisses them.
EdgeStatus = Literal["manual", "suggested", "kept", "dismissed"]


class EdgeOut(SyncableOut):
    src: uuid.UUID
    dst: uuid.UUID
    type: str
    status: str
    reason: str | None
    score: float | None
    expires_at: datetime | None
