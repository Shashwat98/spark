"""Phase 2 schema (P2-02): jobs, chunks, radar_queries, attachments.

- `jobs`: the worker's queue (D-063), with `run_after` (backoff), `dedupe_key` (unique
  while queued or running) and `lease_until` (a crashed worker's job goes back to queued).
- `chunks`: text, summaries and research forms with `vector(768)` embeddings
  (nomic-embed-text, D-067), an HNSW index for cosine search and a GIN full-text index.
  Needs the pgvector extension, created here.
- `radar_queries`: the research radar's searches per idea.
- `attachments`: syncable file metadata (50 MB limit, D-066); the file uploads separately.

Revision ID: 0003_phase2_schema
Revises: 0002_serialise_server_seq
Create Date: 2026-10-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0003_phase2_schema"
down_revision: str | Sequence[str] | None = "0002_serialise_server_seq"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Frozen copies (migrations must not import app code that may change later).
EMBED_DIM = 768
MAX_ATTACHMENT_BYTES = 52428800


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "jobs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("priority", sa.Integer(), server_default=sa.text("100"), nullable=False),
        sa.Column("status", sa.Text(), server_default="queued", nullable=False),
        sa.Column(
            "input",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("output", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("prompt_name", sa.Text(), nullable=True),
        sa.Column("prompt_version", sa.Text(), nullable=True),
        sa.Column("model", sa.Text(), nullable=True),
        sa.Column("dedupe_key", sa.Text(), nullable=True),
        sa.Column(
            "run_after", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status in ('queued', 'running', 'done', 'failed', 'parked')",
            name=op.f("ck_jobs_status"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_jobs")),
    )
    op.create_index(
        "uq_jobs_dedupe_key_open",
        "jobs",
        ["dedupe_key"],
        unique=True,
        postgresql_where=sa.text("status in ('queued', 'running')"),
    )
    op.create_index(
        "ix_jobs_claim",
        "jobs",
        ["priority", "created_at"],
        postgresql_where=sa.text("status = 'queued'"),
    )

    op.create_table(
        "chunks",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("node_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("locator", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("token_count", sa.Integer(), nullable=True),
        sa.Column("embedding", Vector(EMBED_DIM), nullable=True),
        sa.Column("embedding_model", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "kind in ('content', 'summary', 'research_form')", name=op.f("ck_chunks_kind")
        ),
        sa.ForeignKeyConstraint(
            ["node_id"],
            ["nodes.id"],
            name=op.f("fk_chunks_node_id_nodes"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chunks")),
        sa.UniqueConstraint("node_id", "kind", "seq", name=op.f("uq_chunks_node_id_kind_seq")),
    )
    op.create_index(
        "ix_chunks_embedding_hnsw",
        "chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.create_index(
        "ix_chunks_text_fts",
        "chunks",
        [sa.text("to_tsvector('english', text)")],
        postgresql_using="gin",
    )

    op.create_table(
        "radar_queries",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("idea_node_id", sa.Uuid(), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column(
            "sources",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{arxiv,semantic_scholar}'"),
            nullable=False,
        ),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["idea_node_id"], ["nodes.id"], name=op.f("fk_radar_queries_idea_node_id_nodes")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_radar_queries")),
    )
    op.create_index(
        op.f("ix_radar_queries_idea_node_id"), "radar_queries", ["idea_node_id"], unique=False
    )

    op.create_table(
        "attachments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("node_id", sa.Uuid(), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("mime_type", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("server_seq", sa.BigInteger(), nullable=False),
        sa.Column("origin_device", sa.Text(), nullable=False),
        sa.CheckConstraint(
            f"size_bytes >= 0 and size_bytes <= {MAX_ATTACHMENT_BYTES}",
            name=op.f("ck_attachments_size_bytes"),
        ),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name=op.f("ck_attachments_sha256")),
        sa.ForeignKeyConstraint(
            ["node_id"], ["nodes.id"], name=op.f("fk_attachments_node_id_nodes")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attachments")),
    )
    op.create_index(op.f("ix_attachments_node_id"), "attachments", ["node_id"], unique=False)
    op.create_index(op.f("ix_attachments_server_seq"), "attachments", ["server_seq"], unique=False)
    op.execute(
        "CREATE TRIGGER attachments_set_server_seq BEFORE INSERT OR UPDATE ON attachments "
        "FOR EACH ROW EXECUTE FUNCTION set_server_seq()"
    )


def downgrade() -> None:
    op.drop_table("attachments")  # its indexes and trigger go with it
    op.drop_table("radar_queries")
    op.drop_table("chunks")
    op.drop_table("jobs")
    op.execute("DROP EXTENSION IF EXISTS vector")
