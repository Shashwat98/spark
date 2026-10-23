"""API schemas for nodes: every type from Phase 2 (P2-06, D-072); Phase 1 made captures only."""

import uuid
from typing import Annotated, Any, Literal

from pydantic import StringConstraints

from app.schemas.tracking import SyncableCreate, SyncableOut, SyncablePatch

CaptureType = Literal["note", "idea", "source"]  # thought (note or idea, D-032) or link
NodeType = Literal[
    "note", "source", "idea", "topic", "person", "goal", "milestone", "target",
    "journal_entry", "review",
]  # fmt: skip
NodeStatus = Literal["active", "archived"]  # what a device sets
# "suggested" is the radar's (a paper not yet kept); a device can only move it on.
SyncedNodeStatus = Literal["active", "archived", "suggested"]

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Body = Annotated[str, StringConstraints(max_length=100_000)]
Url = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2048)]


class NodeCreate(SyncableCreate):
    type: NodeType
    title: Title | None = None  # defaults to the body's first line, or the URL for a link
    body: Body | None = None  # markdown; for a link, the shared text or the user's note
    area_id: uuid.UUID | None = None
    source_url: Url | None = None  # required for a link, not allowed otherwise
    private: bool | None = None  # defaults to true for journal entries, false otherwise


class NodePatch(SyncablePatch):
    NOT_NULL = frozenset({"type", "title", "private", "status"})

    type: NodeType | None = None  # among note, idea, topic and person only
    title: Title | None = None
    body: Body | None = None
    area_id: uuid.UUID | None = None
    source_url: Url | None = None
    private: bool | None = None
    status: NodeStatus | None = None


class NodeOut(SyncableOut):
    type: str
    title: str
    body: str | None
    metadata: dict[str, Any]
    area_id: uuid.UUID | None
    private: bool
    source_url: str | None
    status: str

    @classmethod
    def from_node(cls, node: Any) -> "NodeOut":
        # The model attribute is metadata_ ("metadata" is reserved on SQLAlchemy classes).
        fields = {name: getattr(node, name) for name in cls.model_fields if name != "metadata"}
        return cls(**fields, metadata=node.metadata_)
