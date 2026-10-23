"""API schemas for edges (links between nodes): P2-02 sync, P2-06 REST (D-068, D-072)."""

import uuid
from datetime import datetime
from typing import Literal

from app.schemas.tracking import SyncableCreate, SyncableOut, SyncablePatch

EdgeType = Literal[
    "relates_to", "derived_from", "supports_goal", "part_of", "mentions", "contradicts", "extends"
]
# "suggested" edges are written by the laptop only; a device keeps or dismisses them.
EdgeStatus = Literal["manual", "suggested", "kept", "dismissed"]


class EdgeCreate(SyncableCreate):
    """A link made by hand. `mentions` come from [[links]] in a note's text instead."""

    src: uuid.UUID
    dst: uuid.UUID
    type: EdgeType = "relates_to"


class EdgePatch(SyncablePatch):
    """Only the status changes: keep, dismiss, or (Undo) back to suggested."""

    NOT_NULL = frozenset({"status"})

    status: EdgeStatus | None = None


class EdgeOut(SyncableOut):
    src: uuid.UUID
    dst: uuid.UUID
    type: str
    status: str
    reason: str | None
    score: float | None
    expires_at: datetime | None
