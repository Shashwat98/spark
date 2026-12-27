"""One-day changes to a repeating task (P3-14, D-114): `tasks.exceptions`.

Revision ID: 0010_task_exceptions
Revises: 0009_google_auth
Create Date: 2026-12-27

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010_task_exceptions"
down_revision: str | Sequence[str] | None = "0009_google_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("exceptions", postgresql.JSONB(), nullable=True))
    op.create_check_constraint(
        op.f("ck_tasks_exceptions_need_a_rule"), "tasks", "exceptions is null or rrule is not null"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_tasks_exceptions_need_a_rule"), "tasks", type_="check")
    op.drop_column("tasks", "exceptions")
