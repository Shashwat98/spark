"""Schemas for sync push and pull (ARCHITECTURE.md §4).

A pushed row is the client's full copy of the row. Server-owned fields it may echo back
from an earlier pull are ignored, not rejected: `server_seq`, an edge's `reason`, `score`
and `expires_at` (written with a suggestion), an attachment's `storage_path` (set
when the file arrives), and a task's `calendar` (its Google event, P3-12). Calendar
events are pulled only: a device can't push them (P3-01, D-097). A node's `metadata` is
the laptop's too, apart from the keys a device may set (`save_pdf`, P2-09; an edited
`research_form`, P2-12); the rest is ignored.
"""

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.attachments import Filename, MimeType, Sha256, SizeBytes
from app.schemas.common import UtcDatetime
from app.schemas.edges import EdgeStatus, EdgeType
from app.schemas.events import EventCreate
from app.schemas.nodes import NodeCreate, SyncedNodeStatus
from app.schemas.research_forms import DeviceForm
from app.schemas.tasks import TaskCreate, TaskStatus
from app.schemas.tracking import AreaCreate, MetricCreate, SyncableCreate, TrackerCreate

MAX_PUSH_BATCH = 500
MAX_PULL_PAGE = 1000

SERVER_OWNED_FIELDS = frozenset(
    {"server_seq", "reason", "score", "expires_at", "storage_path", "calendar"}
)


class DeviceMetadata(BaseModel):
    """What a device may set in a node's metadata (nodes.DEVICE_METADATA); the rest is the
    laptop's and is ignored. Goal plan nodes are the exception: a device writes their
    metadata whole (P3-02, D-098a), so the other keys are kept here for `_node` to check
    against `schemas/goals.py`; for every other type they're dropped."""

    model_config = ConfigDict(extra="allow")

    save_pdf: bool | None = None  # "Also save the PDF" on a link (P2-09)
    # An idea's research form; only an edit (written_by "you") counts (P2-12, D-078).
    research_form: DeviceForm | None = None
    # "Regenerate" the research form (True), or its Undo (False) (P2-14).
    research_form_requested: bool | None = None


# ---------------------------------------------------------------- full rows, per table
# Times are required here: last-write-wins compares the client's updated_at.


class AreaRow(AreaCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    archived_at: UtcDatetime | None = None


class TrackerRow(TrackerCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    archived_at: UtcDatetime | None = None


class MetricRow(MetricCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    archived_at: UtcDatetime | None = None
    version: int = Field(default=1, ge=1)
    supersedes: uuid.UUID | None = None  # set when a type change made this version offline


class TaskRow(TaskCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    status: TaskStatus = "open"


class EventRow(EventCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None


class NodeRow(NodeCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    status: SyncedNodeStatus = "active"
    metadata: DeviceMetadata = DeviceMetadata()


class EdgeRow(SyncableCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    src: uuid.UUID
    dst: uuid.UUID
    type: EdgeType
    status: EdgeStatus = "manual"


class AttachmentRow(SyncableCreate):
    created_at: UtcDatetime
    updated_at: UtcDatetime
    deleted_at: UtcDatetime | None = None
    node_id: uuid.UUID
    filename: Filename
    mime_type: MimeType
    size_bytes: SizeBytes
    sha256: Sha256


# ---------------------------------------------------------------- push


class Change(BaseModel):
    """One outbox entry: a table name and the full row as the client has it."""

    model_config = ConfigDict(extra="forbid")

    table: str
    row: dict[str, Any]


class PushRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changes: list[Change] = Field(max_length=MAX_PUSH_BATCH)


class Rejected(BaseModel):
    table: str
    id: str | None
    reason: str


class PushResult(BaseModel):
    # Processed, including versions that lost last-write-wins: clear them from the outbox.
    accepted: list[uuid.UUID]
    # Couldn't be applied; keep them aside for the "needs a look" state (D-036).
    rejected: list[Rejected]


# ---------------------------------------------------------------- pull


class PulledRow(BaseModel):
    table: str
    row: dict[str, Any]


class PullResult(BaseModel):
    changes: list[PulledRow]  # ordered by server_seq; tombstones included
    cursor: int  # pass back as ?cursor= next time
    has_more: bool
