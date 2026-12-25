"""API schemas for tasks (one-off and recurring)."""

import datetime as dt
import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import UtcDatetime
from app.schemas.tracking import Name, SyncableCreate, SyncableOut, SyncablePatch

TaskStatus = Literal["open", "done", "archived"]
Notes = Annotated[str, StringConstraints(max_length=5000)]
RRule = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
EstMinutes = Annotated[int, Field(ge=0, le=24 * 60)]


class TaskCreate(SyncableCreate):
    title: Name
    notes: Notes | None = None
    area_id: uuid.UUID | None = None
    goal_id: uuid.UUID | None = None
    due_date: dt.date | None = None  # one-off tasks
    starts_on: dt.date | None = None  # recurring: first occurrence (D-029)
    rrule: RRule | None = None  # recurring: RFC 5545 rule without DTSTART
    est_minutes: EstMinutes | None = None
    start_time: dt.time | None = None  # time of day; needs due_date or rrule (D-098g)


class TaskPatch(SyncablePatch):
    NOT_NULL = frozenset({"title", "status"})

    title: Name | None = None
    notes: Notes | None = None
    area_id: uuid.UUID | None = None
    goal_id: uuid.UUID | None = None
    due_date: dt.date | None = None
    starts_on: dt.date | None = None
    rrule: RRule | None = None
    est_minutes: EstMinutes | None = None
    start_time: dt.time | None = None
    status: TaskStatus | None = None


class TaskOut(SyncableOut):
    title: str
    notes: str | None
    area_id: uuid.UUID | None
    goal_id: uuid.UUID | None
    due_date: dt.date | None
    starts_on: dt.date | None
    rrule: str | None
    est_minutes: int | None
    start_time: dt.time | None
    # The laptop's link to the task's Google event ({event_id, etag, synced_at, …}; P3-12).
    calendar: dict[str, Any] | None
    status: str


class TaskComplete(SyncableCreate):
    """Body of POST /api/tasks/{id}/complete. `id` is the client id of the task_done event."""

    ts: UtcDatetime | None = None  # when it was done; defaults to now
    occurrence_date: dt.date | None = None  # required for recurring tasks


class TodayTask(TaskOut):
    occurrence_date: dt.date | None  # set for recurring tasks
    done: bool


class TodayOut(BaseModel):
    date: dt.date
    today: list[TodayTask]  # due today, or recurring and occurring today
    still_open: list[TodayTask]  # earlier one-off tasks that aren't done (never recurring)
