"""The laptop's Google sign-in (P3-10, D-108): `google_auth`, one server-only row.

Its own table rather than `settings["google_calendar"]`, so the nightly backup can leave
its data out and no backup holds the token.

Revision ID: 0009_google_auth
Revises: 0008_phase3_schema
Create Date: 2026-12-25

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_google_auth"
down_revision: str | Sequence[str] | None = "0008_phase3_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "google_auth",
        sa.Column("id", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("account", sa.Text(), nullable=True),
        sa.Column("refresh_token", sa.Text(), nullable=False),
        sa.Column("access_token", sa.Text(), nullable=True),
        sa.Column("access_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), server_default=sa.text("'connected'"), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("id = 1", name=op.f("ck_google_auth_one_row")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_google_auth")),
    )


def downgrade() -> None:
    op.drop_table("google_auth")
