"""API schemas for tasks (one-off and recurring)."""

import datetime as dt
import uuid
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.schemas.common import UtcDatetime
from app.schemas.tracking import Name, SyncableCreate, SyncableOut, SyncablePatch

TaskStatus = Literal["open", "done", "archived"]
Notes = Annotated[str, StringConstraints(max_length=5000)]
RRule = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
EstMinutes = Annotated[int, Field(ge=0, le=24 * 60)]


def _iso_day(value: str) -> str:
    return dt.date.fromisoformat(value).isoformat()


# Days and times as text, so an exception is the same JSON in the row, the API and Dexie.
IsoDay = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$"), AfterValidator(_iso_day)]
Clock = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class DayChange(BaseModel):
    """What happened to one occurrence of a repeating task ("This one", P3-14, D-114): it's
    skipped, or it's on `day` at `start_time` (null: no time) for `est_minutes` (null: the
    task's own length)."""

    model_config = ConfigDict(extra="forbid")

    skip: bool = False
    day: IsoDay | None = None
    start_time: Clock | None = None
    est_minutes: EstMinutes | None = None

    @model_validator(mode="after")
    def _whole(self) -> "DayChange":
        if self.skip and (self.day or self.start_time or self.est_minutes is not None):
            raise ValueError("a skipped day has no day, time or length")
        if not self.skip and self.day is None:
            raise ValueError("a moved day needs the day it's on")
        return self


Exceptions = Annotated[dict[IsoDay, DayChange], Field(max_length=1000)]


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
    exceptions: Exceptions | None = None  # by original day; needs rrule (D-114)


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
    exceptions: Exceptions | None = None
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
    exceptions: dict[str, DayChange] | None
    # The laptop's link to the task's Google event ({event_id, etag, synced_at, …}; P3-12).
    calendar: dict[str, Any] | None
    status: str


class TaskComplete(SyncableCreate):
    """Body of POST /api/tasks/{id}/complete. `id` is the client id of the task_done event."""

    ts: UtcDatetime | None = None  # when it was done; defaults to now
    occurrence_date: dt.date | None = None  # required for recurring tasks


class TodayTask(TaskOut):
    """With the day's own `start_time` and `est_minutes` when that occurrence was changed."""

    occurrence_date: dt.date | None  # recurring: the occurrence's original day
    done: bool


class TodayOut(BaseModel):
    date: dt.date
    today: list[TodayTask]  # due today, or recurring and occurring today
    still_open: list[TodayTask]  # earlier one-off tasks that aren't done (never recurring)
