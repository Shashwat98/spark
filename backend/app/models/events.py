"""Events: the append-only time series (DATA_MODEL.md, "Events")."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, Double, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin, one_of

EVENT_KINDS = (
    "metric_log", "quick_log", "task_done", "task_skipped",
    "journal_saved", "plan_committed", "plan_adjusted",
    "suggestion_kept", "suggestion_dismissed", "review_completed",
    "distill_requested",
)  # fmt: skip


class Event(SyncableMixin, Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint(one_of("kind", EVENT_KINDS), name="kind"),
        Index("ix_events_metric_id_ts", "metric_id", "ts"),
        Index("ix_events_kind_ts", "kind", "ts"),
    )

    ts: Mapped[datetime]  # when it happened; the user can backdate
    kind: Mapped[str]
    metric_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("metrics.id"))
    node_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("nodes.id"))
    task_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("tasks.id"))
    # boolean (0/1), number, scale (1–5), duration (seconds)
    value_num: Mapped[float | None] = mapped_column(Double)
    value_text: Mapped[str | None]  # choice, text, quick_log raw text
    payload: Mapped[dict[str, Any]] = mapped_column(server_default=text("'{}'::jsonb"))
