"""extracts.format gains 'pdf': a PDF's text, page by page (P2-09).

A PDF extract keeps its pages apart with form feeds, so the chunker can give each chunk
its page numbers.

Revision ID: 0006_pdf_extracts
Revises: 0005_chunk_summaries
Create Date: 2026-10-23

"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006_pdf_extracts"
down_revision: str | Sequence[str] | None = "0005_chunk_summaries"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_extracts_format"), "extracts", type_="check")
    op.create_check_constraint(
        op.f("ck_extracts_format"), "extracts", "format in ('markdown', 'text', 'pdf')"
    )


def downgrade() -> None:
    # Extracts are derived: a PDF's is read again from its file after an upgrade.
    op.execute("delete from extracts where format = 'pdf'")
    op.drop_constraint(op.f("ck_extracts_format"), "extracts", type_="check")
    op.create_check_constraint(op.f("ck_extracts_format"), "extracts", "format in ('markdown', 'text')")
