"""API schemas for nodes. Phase 1 creates only unprocessed captures: notes, ideas, links."""

import uuid
from typing import Annotated, Any, Literal

from pydantic import StringConstraints

from app.schemas.tracking import SyncableCreate, SyncableOut, SyncablePatch

CaptureType = Literal["note", "idea", "source"]  # thought (note or idea, D-032) or link
NodeStatus = Literal["active", "archived"]  # "suggested" is for Phase 2's radar

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Body = Annotated[str, StringConstraints(max_length=100_000)]
Url = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2048)]


class NodeCreate(SyncableCreate):
    type: CaptureType
    title: Title | None = None  # defaults to the body's first line, or the URL for a link
    body: Body | None = None  # markdown; for a link, the shared text or the user's note
    area_id: uuid.UUID | None = None
    source_url: Url | None = None  # required for a link, not allowed otherwise
    private: bool = False


class NodePatch(SyncablePatch):
    NOT_NULL = frozenset({"type", "title", "private", "status"})

    type: CaptureType | None = None  # note ↔ idea only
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
