"""Phase 3 schema (P3-01): task times, the laptop's calendar link on tasks, calendar tables.

- `tasks.start_time`: an optional time of day, only with a due_date or an rrule (D-098g).
- `tasks.calendar`: the laptop's record of the Google event a task wrote (server-owned).
- `calendar_events`: syncable, written only by the laptop (devices pull, never push).
- `calendar_sync`: server-only, one row per Google calendar.

Revision ID: 0008_phase3_schema
Revises: 0007_link_suggestions
Create Date: 2026-12-22

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_phase3_schema"
down_revision: str | Sequence[str] | None = "0007_link_suggestions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("start_time", sa.Time(), nullable=True))
    op.add_column("tasks", sa.Column("calendar", postgresql.JSONB(), nullable=True))
    op.create_check_constraint(
        op.f("ck_tasks_start_time_needs_a_day"),
        "tasks",
        "start_time is null or due_date is not null or rrule is not null",
    )

    op.create_table(
        "calendar_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("calendar_id", sa.Text(), nullable=False),
        sa.Column("event_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("all_day", sa.Boolean(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("busy", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("spark_task_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("server_seq", sa.BigInteger(), nullable=False),
        sa.Column("origin_device", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "(all_day and start_date is not null and end_date is not null"
            " and starts_at is null and ends_at is null)"
            " or (not all_day and starts_at is not null and ends_at is not null"
            " and start_date is null and end_date is null)",
            name=op.f("ck_calendar_events_when"),
        ),
        sa.CheckConstraint(
            "(all_day and end_date > start_date) or (not all_day and ends_at >= starts_at)",
            name=op.f("ck_calendar_events_order"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_events")),
    )
    op.create_index(op.f("ix_calendar_events_server_seq"), "calendar_events", ["server_seq"])
    op.create_index(
        "ix_calendar_events_starts_at",
        "calendar_events",
        ["starts_at"],
        postgresql_where=sa.text("not all_day"),
    )
    op.create_index(
        "ix_calendar_events_start_date",
        "calendar_events",
        ["start_date"],
        postgresql_where=sa.text("all_day"),
    )
    op.execute(
        "CREATE TRIGGER calendar_events_set_server_seq BEFORE INSERT OR UPDATE ON calendar_events "
        "FOR EACH ROW EXECUTE FUNCTION set_server_seq()"
    )

    op.create_table(
        "calendar_sync",
        sa.Column("calendar_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("read", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_spark", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("sync_token", sa.Text(), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("calendar_id", name=op.f("pk_calendar_sync")),
    )


def downgrade() -> None:
    op.drop_table("calendar_sync")
    op.drop_table("calendar_events")  # its indexes and trigger go with it
    op.drop_constraint(op.f("ck_tasks_start_time_needs_a_day"), "tasks", type_="check")
    op.drop_column("tasks", "calendar")
    op.drop_column("tasks", "start_time")
