"""chunks.summary: each content chunk's own summary (P2-08).

The map step of map-reduce summaries writes it chunk by chunk, so summarising a long
document resumes where it stopped.

Revision ID: 0005_chunk_summaries
Revises: 0004_extracts
Create Date: 2026-10-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_chunk_summaries"
down_revision: str | Sequence[str] | None = "0004_extracts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("chunks", sa.Column("summary", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("chunks", "summary")
