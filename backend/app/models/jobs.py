"""Server-only work tables: the job queue and the research radar's queries. DATA_MODEL.md."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import ARRAY, CheckConstraint, ForeignKey, Index, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, one_of

JOB_STATUSES = ("queued", "running", "done", "failed", "parked")
# Priorities (ARCHITECTURE §5): lower runs sooner.
PRIORITY_INTERACTIVE = 10
PRIORITY_POST_SYNC = 50
PRIORITY_BACKGROUND = 100
PRIORITY_LOWEST = 200  # a big PDF's summaries (P2-09, D-066): after everything else


class Job(Base):
    """One unit of worker work (D-063). Claimed with FOR UPDATE SKIP LOCKED."""

    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(one_of("status", JOB_STATUSES), name="status"),
        # The same work can't be queued twice (e.g. a re-sent sync batch), but it can run
        # again once it's finished.
        Index(
            "uq_jobs_dedupe_key_open",
            "dedupe_key",
            unique=True,
            postgresql_where=text("status in ('queued', 'running')"),
        ),
        # The claim query: queued jobs by priority, then age.
        Index(
            "ix_jobs_claim",
            "priority",
            "created_at",
            postgresql_where=text("status = 'queued'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    kind: Mapped[str]  # embed, chunk_summarise, research_form, link_suggest, map_quick_log, …
    priority: Mapped[int] = mapped_column(server_default=text("100"))
    status: Mapped[str] = mapped_column(server_default="queued")
    input: Mapped[dict[str, Any]] = mapped_column(server_default=text("'{}'::jsonb"))
    output: Mapped[dict[str, Any] | None]
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    error: Mapped[str | None]
    prompt_name: Mapped[str | None]
    prompt_version: Mapped[str | None]
    model: Mapped[str | None]
    dedupe_key: Mapped[str | None]
    run_after: Mapped[datetime] = mapped_column(server_default=func.now())  # backoff
    lease_until: Mapped[datetime | None]  # a running job past this is back to queued
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]


class RadarQuery(Base):
    """A search the research radar runs for an idea, derived from its research form."""

    __tablename__ = "radar_queries"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    idea_node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), index=True)
    query: Mapped[str]
    sources: Mapped[list[str]] = mapped_column(
        ARRAY(Text), server_default=text("'{arxiv,semantic_scholar}'")
    )
    last_run_at: Mapped[datetime | None]
    active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
