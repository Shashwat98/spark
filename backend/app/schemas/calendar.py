"""API schemas for Google Calendar (Phase 3, D-097): pulled events (P3-01) and the
connection in Settings (P3-10, D-108)."""

import datetime as dt
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.tracking import SyncableOut


class CalendarEventOut(SyncableOut):
    """A calendar event as devices pull it: read only, written by the laptop (P3-01)."""

    calendar_id: str
    event_id: str
    title: str
    all_day: bool
    starts_at: dt.datetime | None
    ends_at: dt.datetime | None
    start_date: dt.date | None
    end_date: dt.date | None  # exclusive, as Google gives it
    busy: bool
    spark_task_id: uuid.UUID | None


class CalendarOut(BaseModel):
    id: str
    name: str
    read: bool
    is_spark: bool  # Spark's own calendar: it writes timed tasks there (P3-12), not a choice


class CalendarStatusOut(BaseModel):
    configured: bool  # GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are in .env
    state: Literal["not_connected", "connected", "needs_reconnect"]
    account: str | None
    problem: str | None  # "Can't reach Google", while it lasts
    last_synced_at: dt.datetime | None  # the calendars read (P3-11 syncs them)
    send_tasks: bool  # "Send timed tasks to Google Calendar" (P3-12)
    calendars: list[CalendarOut]


class CalendarPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    send_tasks: bool


class CalendarReadPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    read: dict[str, bool]  # calendar id → read it or not
