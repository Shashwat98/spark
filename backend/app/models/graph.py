"""Knowledge graph: nodes and edges (DATA_MODEL.md, "Knowledge graph")."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import REAL, CheckConstraint, ForeignKey, Index, func, text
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


JUDGE_EDGE_TYPES = ("relates_to", "extends", "contradicts")  # what the link judge may pick
JUDGE_STRENGTHS = ("strong", "some", "weak")


class LinkSuggestion(Base):
    """One pair the link judge looked at (server-only, P2-11, ARCHITECTURE §8).

    Every judged pair is kept, related or not, so a pair is judged only once. The rows
    that became suggestions point at their edge, and keep/dismiss rates per pair type,
    prompt version and model are read from those edges' current status (D-077).
    """

    __tablename__ = "link_suggestions"
    __table_args__ = (
        CheckConstraint("node_id <> candidate_id", name="distinct_nodes"),
        CheckConstraint(
            f"edge_type is null or {one_of('edge_type', JUDGE_EDGE_TYPES)}", name="edge_type"
        ),
        CheckConstraint(
            f"strength is null or {one_of('strength', JUDGE_STRENGTHS)}", name="strength"
        ),
        # A pair, either way round, is judged once.
        Index(
            "uq_link_suggestions_pair",
            func.least(text("node_id"), text("candidate_id")),
            func.greatest(text("node_id"), text("candidate_id")),
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), index=True)  # judged for
    candidate_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), index=True)
    pair_type: Mapped[str]  # the two node types, sorted: "idea-source"
    similarity: Mapped[float] = mapped_column(REAL)  # best chunk cosine similarity
    related: Mapped[bool]
    edge_type: Mapped[str | None]
    strength: Mapped[str | None]
    reason: Mapped[str | None]
    score: Mapped[float | None] = mapped_column(REAL)
    edge_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("edges.id"))  # if suggested
    job_id: Mapped[uuid.UUID | None]
    prompt_name: Mapped[str]
    prompt_version: Mapped[str]
    model: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
