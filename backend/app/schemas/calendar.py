"""API schemas for Google Calendar (Phase 3, D-097)."""

import datetime as dt
import uuid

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
