"""Tasks: one-off and recurring (DATA_MODEL.md, "Tasks")."""

import uuid
from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin, one_of

TASK_STATUSES = ("open", "done", "archived")


class Task(SyncableMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (CheckConstraint(one_of("status", TASK_STATUSES), name="status"),)

    title: Mapped[str]
    notes: Mapped[str | None]
    area_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("areas.id"))
    goal_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("nodes.id"))  # a 'goal' node
    due_date: Mapped[date | None]  # one-off tasks
    starts_on: Mapped[date | None]  # recurring tasks: first occurrence, the rrule's DTSTART (D-029)
    rrule: Mapped[str | None]  # RFC 5545, e.g. 'FREQ=WEEKLY;BYDAY=MO,WE,FR'
    est_minutes: Mapped[int | None]
    status: Mapped[str] = mapped_column(server_default="open")
