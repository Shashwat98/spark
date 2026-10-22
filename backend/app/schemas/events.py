"""API schemas for events (the append-only time series)."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.schemas.common import UtcDatetime
from app.schemas.tracking import SyncableCreate, SyncableOut

EventKind = Literal[
    "metric_log",
    "quick_log",
    "task_done",
    "task_skipped",
    "journal_saved",
    "plan_committed",
    "plan_adjusted",
    "suggestion_kept",
    "suggestion_dismissed",
    "review_completed",
    "distill_requested",
]


class EventCreate(SyncableCreate):
    ts: UtcDatetime | None = None  # when it happened; defaults to now; backdating is fine
    kind: EventKind
    metric_id: uuid.UUID | None = None
    node_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    value_num: float | None = None
    value_text: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class EventOut(SyncableOut):
    ts: datetime
    kind: str
    metric_id: uuid.UUID | None
    node_id: uuid.UUID | None
    task_id: uuid.UUID | None
    value_num: float | None
    value_text: str | None
    payload: dict[str, Any]
