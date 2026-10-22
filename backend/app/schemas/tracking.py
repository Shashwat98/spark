"""API schemas for areas, trackers and metrics.

These check shapes only. Rules that span fields (cadence vs days, options per metric
type) live in app.services.tracking_rules so sync applies exactly the same ones.
"""

import uuid
from datetime import datetime
from typing import Annotated, Any, ClassVar, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    model_validator,
)

from app.schemas.common import UtcDatetime

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Cadence = Literal["daily", "weekly", "days", "whenever"]
MetricType = Literal["boolean", "number", "scale", "duration", "choice", "text"]


class SyncableCreate(BaseModel):
    """Fields a client sends when it creates a syncable row. The id is always the client's."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    created_at: UtcDatetime | None = None  # defaults to now
    updated_at: UtcDatetime | None = None  # defaults to created_at
    origin_device: Annotated[str, StringConstraints(min_length=1, max_length=64)] = "web"


class SyncablePatch(BaseModel):
    """Partial update. Only the fields sent are changed; `null` clears a nullable field."""

    model_config = ConfigDict(extra="forbid")
    # Fields that may be omitted but never set to null.
    NOT_NULL: ClassVar[frozenset[str]] = frozenset()

    updated_at: UtcDatetime | None = None  # defaults to now

    @model_validator(mode="after")
    def _no_null_for_required(self) -> Self:
        for name in self.NOT_NULL & self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} can't be null")
        return self

    def changes(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.model_fields_set if k != "updated_at"}


class SyncableOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None
    server_seq: int
    origin_device: str


# ---------------------------------------------------------------- areas


class AreaCreate(SyncableCreate):
    name: Name
    colour: ShortText | None = None
    icon: ShortText | None = None
    gamified: bool = True
    sort_order: int | None = None


class AreaPatch(SyncablePatch):
    NOT_NULL = frozenset({"name", "gamified"})

    name: Name | None = None
    colour: ShortText | None = None
    icon: ShortText | None = None
    gamified: bool | None = None
    sort_order: int | None = None
    archived_at: UtcDatetime | None = None


class AreaOut(SyncableOut):
    name: str
    colour: str | None
    icon: str | None
    gamified: bool
    sort_order: int | None
    archived_at: datetime | None


# ---------------------------------------------------------------- trackers


class TrackerCreate(SyncableCreate):
    area_id: uuid.UUID
    name: Name
    description: Annotated[str, StringConstraints(max_length=2000)] | None = None
    cadence: Cadence = "daily"
    cadence_days: list[int] | None = None
    sort_order: int | None = None


class TrackerPatch(SyncablePatch):
    NOT_NULL = frozenset({"area_id", "name", "cadence"})

    area_id: uuid.UUID | None = None
    name: Name | None = None
    description: Annotated[str, StringConstraints(max_length=2000)] | None = None
    cadence: Cadence | None = None
    cadence_days: list[int] | None = None
    sort_order: int | None = None
    archived_at: UtcDatetime | None = None


class TrackerOut(SyncableOut):
    area_id: uuid.UUID
    name: str
    description: str | None
    cadence: str
    cadence_days: list[int] | None
    sort_order: int | None
    archived_at: datetime | None


# ---------------------------------------------------------------- metrics


class MetricCreate(SyncableCreate):
    tracker_id: uuid.UUID
    name: Name
    type: MetricType
    unit: ShortText | None = None
    options: dict[str, Any] | None = None
    target: dict[str, Any] | None = None
    sort_order: int | None = None


class MetricPatch(SyncablePatch):
    NOT_NULL = frozenset({"name", "type"})

    name: Name | None = None
    # Accepted only so a changed type can be refused with a clear 409 (types are immutable).
    type: MetricType | None = None
    unit: ShortText | None = None
    options: dict[str, Any] | None = None
    target: dict[str, Any] | None = None
    sort_order: int | None = None
    archived_at: UtcDatetime | None = None


class MetricNewVersion(SyncableCreate):
    """Body of POST /api/metrics/{id}/new-version. `id` is the new version's client id."""

    type: MetricType
    name: Name | None = None  # defaults to the old version's name
    unit: ShortText | None = None
    options: dict[str, Any] | None = None
    target: dict[str, Any] | None = None


class MetricOut(SyncableOut):
    tracker_id: uuid.UUID
    name: str
    type: str
    unit: str | None
    options: dict[str, Any] | None
    target: dict[str, Any] | None
    version: int
    supersedes: uuid.UUID | None
    sort_order: int | None
    archived_at: datetime | None
