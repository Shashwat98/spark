"""Serialise syncable writes so server_seq order is commit order (P1-08).

With a plain sequence, transaction A can take server_seq 10, transaction B take 11, and
B commit first. A client that pulls in between moves its cursor to 11 and never sees
row 10. The trigger now takes a transaction-scoped advisory lock before nextval(), so
writers to syncable tables commit one at a time, in server_seq order. Readers aren't
blocked; with one user and short requests the wait is negligible.

Revision ID: 0002_serialise_server_seq
Revises: 4d212e892ecd
Create Date: 2026-10-22

"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_serialise_server_seq"
down_revision: str | Sequence[str] | None = "4d212e892ecd"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION set_server_seq() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            -- Held until this transaction ends: the next writer waits, so server_seq
            -- values become visible in increasing order and pull cursors never skip a row.
            PERFORM pg_advisory_xact_lock(hashtext('spark.server_seq'));
            NEW.server_seq := nextval('server_seq');
            RETURN NEW;
        END
        $$
        """
    )


def downgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION set_server_seq() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            NEW.server_seq := nextval('server_seq');
            RETURN NEW;
        END
        $$
        """
    )
