"""link_suggestions: every pair the link judge looked at (P2-11).

Server-only. A pair, either way round, is judged once; the rows that became suggestions
point at their edge, so keep/dismiss rates per pair type, prompt version and model come
from SQL over the edges' current status (D-077).

Revision ID: 0007_link_suggestions
Revises: 0006_pdf_extracts
Create Date: 2026-10-26

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_link_suggestions"
down_revision: str | Sequence[str] | None = "0006_pdf_extracts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "link_suggestions",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("node_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("pair_type", sa.Text(), nullable=False),
        sa.Column("similarity", postgresql.REAL(), nullable=False),
        sa.Column("related", sa.Boolean(), nullable=False),
        sa.Column("edge_type", sa.Text(), nullable=True),
        sa.Column("strength", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("score", postgresql.REAL(), nullable=True),
        sa.Column("edge_id", sa.Uuid(), nullable=True),
        sa.Column("job_id", sa.Uuid(), nullable=True),
        sa.Column("prompt_name", sa.Text(), nullable=False),
        sa.Column("prompt_version", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint("node_id <> candidate_id", name=op.f("ck_link_suggestions_distinct_nodes")),
        sa.CheckConstraint(
            "edge_type is null or edge_type in ('relates_to', 'extends', 'contradicts')",
            name=op.f("ck_link_suggestions_edge_type"),
        ),
        sa.CheckConstraint(
            "strength is null or strength in ('strong', 'some', 'weak')",
            name=op.f("ck_link_suggestions_strength"),
        ),
        sa.ForeignKeyConstraint(
            ["node_id"], ["nodes.id"], name=op.f("fk_link_suggestions_node_id_nodes")
        ),
        sa.ForeignKeyConstraint(
            ["candidate_id"], ["nodes.id"], name=op.f("fk_link_suggestions_candidate_id_nodes")
        ),
        sa.ForeignKeyConstraint(
            ["edge_id"], ["edges.id"], name=op.f("fk_link_suggestions_edge_id_edges")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_link_suggestions")),
    )
    op.create_index(op.f("ix_link_suggestions_node_id"), "link_suggestions", ["node_id"])
    op.create_index(op.f("ix_link_suggestions_candidate_id"), "link_suggestions", ["candidate_id"])
    op.create_index(
        "uq_link_suggestions_pair",
        "link_suggestions",
        [sa.text("least(node_id, candidate_id)"), sa.text("greatest(node_id, candidate_id)")],
        unique=True,
    )


def downgrade() -> None:
    op.drop_table("link_suggestions")
