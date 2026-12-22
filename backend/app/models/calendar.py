"""Google Calendar (Phase 3, D-097): events read from Google, and each calendar's sync state.

`calendar_events` is synced so the phone can show the day's events offline, but only the
laptop writes it: devices may pull it, never push it. `calendar_sync` is server-only.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin

# Names a uuid5 calendar event id: (calendar id, event id, occurrence start), so reading
# the same occurrence again updates its row instead of adding another.
CALENDAR_EVENT_NAMESPACE = uuid.UUID("6f0c8a52-3f7e-4b8e-9a51-2c4d7e1b9f30")


def calendar_event_id(calendar_id: str, event_id: str, occurrence_start: str) -> uuid.UUID:
    return uuid.uuid5(CALENDAR_EVENT_NAMESPACE, f"{calendar_id}\n{event_id}\n{occurrence_start}")


class CalendarEvent(SyncableMixin, Base):
    """One occurrence of a Google event (recurring events are read expanded).

    A timed event has `starts_at` and `ends_at`; an all-day event has `start_date` and
    `end_date` (exclusive, as Google gives it). `spark_task_id` is set for an event in the
    Spark calendar that a Spark task wrote, so Today shows the task, not both.
    """

    __tablename__ = "calendar_events"
    __table_args__ = (
        CheckConstraint(
            "(all_day and start_date is not null and end_date is not null"
            " and starts_at is null and ends_at is null)"
            " or (not all_day and starts_at is not null and ends_at is not null"
            " and start_date is null and end_date is null)",
            name="when",
        ),
        CheckConstraint(
            "(all_day and end_date > start_date) or (not all_day and ends_at >= starts_at)",
            name="order",
        ),
        Index("ix_calendar_events_starts_at", "starts_at", postgresql_where=text("not all_day")),
        Index("ix_calendar_events_start_date", "start_date", postgresql_where=text("all_day")),
    )

    calendar_id: Mapped[str]  # Google's calendar id
    event_id: Mapped[str]  # Google's event id (an instance id for a recurring occurrence)
    title: Mapped[str]
    all_day: Mapped[bool]
    starts_at: Mapped[datetime | None]
    ends_at: Mapped[datetime | None]
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]  # exclusive
    busy: Mapped[bool] = mapped_column(server_default=text("true"))  # Google's "opaque"
    spark_task_id: Mapped[uuid.UUID | None]  # not a foreign key: the task may be gone


class CalendarSync(Base):
    """Server-only: one row per Google calendar the laptop knows about."""

    __tablename__ = "calendar_sync"

    calendar_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    read: Mapped[bool] = mapped_column(server_default=text("false"))  # chosen to read
    is_spark: Mapped[bool] = mapped_column(server_default=text("false"))  # Spark's own calendar
    sync_token: Mapped[str | None]  # Google's incremental-sync token
    last_synced_at: Mapped[datetime | None]
    last_error: Mapped[str | None]
