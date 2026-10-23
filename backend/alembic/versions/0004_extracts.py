"""extracts: the text read from a link's page (P2-07).

Server-only. One row per node; the chunker (P2-08) reads it for links, and a node's body
for thoughts. Deleted with its node.

Revision ID: 0004_extracts
Revises: 0003_phase2_schema
Create Date: 2026-10-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_extracts"
down_revision: str | Sequence[str] | None = "0003_phase2_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "extracts",
        sa.Column("node_id", sa.Uuid(), nullable=False),
        sa.Column("format", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("content_sha256", sa.Text(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column(
            "fetched_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("format in ('markdown', 'text')", name=op.f("ck_extracts_format")),
        sa.ForeignKeyConstraint(
            ["node_id"], ["nodes.id"], name=op.f("fk_extracts_node_id_nodes"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("node_id", name=op.f("pk_extracts")),
    )


def downgrade() -> None:
    op.drop_table("extracts")
