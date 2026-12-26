"""Tasks: one-off and recurring (DATA_MODEL.md, "Tasks")."""

import uuid
from datetime import date, time
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Time
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin, one_of

TASK_STATUSES = ("open", "done", "archived")


class Task(SyncableMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint(one_of("status", TASK_STATUSES), name="status"),
        CheckConstraint(
            "start_time is null or due_date is not null or rrule is not null",
            name="start_time_needs_a_day",
        ),
        CheckConstraint("exceptions is null or rrule is not null", name="exceptions_need_a_rule"),
    )

    title: Mapped[str]
    notes: Mapped[str | None]
    area_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("areas.id"))
    goal_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("nodes.id"))  # a 'goal' node
    due_date: Mapped[date | None]  # one-off tasks
    starts_on: Mapped[date | None]  # recurring tasks: first occurrence, the rrule's DTSTART (D-029)
    rrule: Mapped[str | None]  # RFC 5545, e.g. 'FREQ=WEEKLY;BYDAY=MO,WE,FR'
    # One occurrence moved, resized or skipped (P3-14, D-114): {original day: {skip, day,
    # start_time, est_minutes}}. Read it through `services.tasks.occurrences_on`.
    exceptions: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    est_minutes: Mapped[int | None]
    # Optional time of day (P3-01, D-098g): only with a due_date or an rrule. A timed task
    # goes to the Spark calendar in Google (P3-12); its length is est_minutes.
    start_time: Mapped[time | None] = mapped_column(Time)
    # The laptop's: the Google event this task wrote ({calendar_id, event_id, etag, synced_at,
    # sent, ended?}; P3-12). Sync ignores it from devices (SERVER_OWNED_FIELDS).
    calendar: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    status: Mapped[str] = mapped_column(server_default="open")
