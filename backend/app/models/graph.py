"""Knowledge graph: nodes and edges (DATA_MODEL.md, "Knowledge graph")."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import REAL, CheckConstraint, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin, one_of

NODE_TYPES = (
    "note", "source", "idea", "topic", "person",
    "goal", "milestone", "target",
    "journal_entry", "review",
)  # fmt: skip
NODE_STATUSES = ("active", "suggested", "archived")
EDGE_TYPES = (
    "relates_to", "derived_from", "supports_goal", "part_of",
    "mentions", "contradicts", "extends",
)  # fmt: skip
EDGE_STATUSES = ("manual", "suggested", "kept", "dismissed")


class Node(SyncableMixin, Base):
    __tablename__ = "nodes"
    __table_args__ = (
        CheckConstraint(one_of("type", NODE_TYPES), name="type"),
        CheckConstraint(one_of("status", NODE_STATUSES), name="status"),
    )

    type: Mapped[str]
    title: Mapped[str]
    body: Mapped[str | None]  # markdown
    # "metadata" is reserved on declarative classes, so the attribute is metadata_.
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", server_default=text("'{}'::jsonb")
    )
    area_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("areas.id"))
    private: Mapped[bool] = mapped_column(server_default=text("false"))
    source_url: Mapped[str | None]
    status: Mapped[str] = mapped_column(server_default="active")


class Edge(SyncableMixin, Base):
    __tablename__ = "edges"
    __table_args__ = (
        CheckConstraint(one_of("type", EDGE_TYPES), name="type"),
        CheckConstraint(one_of("status", EDGE_STATUSES), name="status"),
        Index(
            "uq_edges_src_dst_type_live",
            "src",
            "dst",
            "type",
            unique=True,
            postgresql_where=text("deleted_at is null"),
        ),
    )

    src: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    dst: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    type: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="manual")
    reason: Mapped[str | None]  # the LLM's one-line why, for suggestions
    score: Mapped[float | None] = mapped_column(REAL)
    expires_at: Mapped[datetime | None]  # suggested edges fade after 30 days
