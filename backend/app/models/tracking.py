"""Areas → trackers → metrics (DATA_MODEL.md, "Tracking")."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin, one_of

CADENCES = ("daily", "weekly", "days", "whenever")
METRIC_TYPES = ("boolean", "number", "scale", "duration", "choice", "text")


class Area(SyncableMixin, Base):
    __tablename__ = "areas"

    name: Mapped[str]
    colour: Mapped[str | None]
    icon: Mapped[str | None]
    gamified: Mapped[bool] = mapped_column(server_default=text("true"))
    sort_order: Mapped[int | None]
    archived_at: Mapped[datetime | None]


class Tracker(SyncableMixin, Base):
    __tablename__ = "trackers"
    __table_args__ = (
        CheckConstraint(one_of("cadence", CADENCES), name="cadence"),
        # D-025: one weekday for 'weekly', one or more for 'days', none otherwise; ISO 1–7.
        # The "is not null" checks matter: cardinality(NULL) is NULL, which a CHECK accepts.
        CheckConstraint(
            "(cadence in ('daily', 'whenever') and cadence_days is null)"
            " or (cadence = 'weekly' and cadence_days is not null"
            " and cardinality(cadence_days) = 1)"
            " or (cadence = 'days' and cadence_days is not null"
            " and cardinality(cadence_days) >= 1)",
            name="cadence_days_match_cadence",
        ),
        CheckConstraint(
            "cadence_days <@ array[1, 2, 3, 4, 5, 6, 7]::smallint[]",
            name="cadence_days_are_iso_weekdays",
        ),
    )

    area_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("areas.id"))
    name: Mapped[str]
    description: Mapped[str | None]
    cadence: Mapped[str] = mapped_column(server_default="daily")
    cadence_days: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    sort_order: Mapped[int | None]
    archived_at: Mapped[datetime | None]


class Metric(SyncableMixin, Base):
    __tablename__ = "metrics"
    __table_args__ = (CheckConstraint(one_of("type", METRIC_TYPES), name="type"),)

    tracker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trackers.id"))
    name: Mapped[str]
    # Immutable once created; a type change is a new version (DATA_MODEL.md, D-005).
    type: Mapped[str]
    unit: Mapped[str | None]
    options: Mapped[dict[str, Any] | None]  # per-type settings (D-027)
    target: Mapped[dict[str, Any] | None]
    version: Mapped[int] = mapped_column(server_default=text("1"))
    supersedes: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("metrics.id"))
    sort_order: Mapped[int | None]
    archived_at: Mapped[datetime | None]
