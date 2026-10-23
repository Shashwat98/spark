"""Ingestion: attachments (syncable) and chunks with embeddings (server-only). DATA_MODEL.md."""

import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy import (
    text as sql_text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SyncableMixin, one_of

# Fixed by the embedding model (nomic-embed-text, D-067). Changing the model means a
# migration to the new dimension and re-embedding every chunk.
EMBED_DIM = 768
MAX_ATTACHMENT_BYTES = 50 * 1024 * 1024  # 50 MB (D-066)
CHUNK_KINDS = ("content", "summary", "research_form")
EXTRACT_FORMATS = ("markdown", "text", "pdf")  # pdf: pages apart with form feeds (P2-09)


class Attachment(SyncableMixin, Base):
    """A file on a node. The row syncs; the file uploads separately, after the row."""

    __tablename__ = "attachments"
    __table_args__ = (
        CheckConstraint(
            f"size_bytes >= 0 and size_bytes <= {MAX_ATTACHMENT_BYTES}", name="size_bytes"
        ),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256"),
    )

    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), index=True)
    filename: Mapped[str]
    mime_type: Mapped[str]
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str]  # de-duplication and integrity
    storage_path: Mapped[str | None]  # under DATA_DIR on the laptop; null until uploaded


class Extract(Base):
    """The text read from a link's page (server-only, P2-07): what the chunker reads for it.

    Thoughts need no extract: their body is their text. Kept off the node so whole articles
    never sync to the phone.
    """

    __tablename__ = "extracts"
    __table_args__ = (CheckConstraint(one_of("format", EXTRACT_FORMATS), name="format"),)

    node_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), primary_key=True
    )
    format: Mapped[str]
    text: Mapped[str]
    source_url: Mapped[str | None]  # the address actually read (after redirects)
    content_sha256: Mapped[str]
    char_count: Mapped[int]
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Chunk(Base):
    """A piece of a node's text, its summary or an idea's research form, with its embedding."""

    __tablename__ = "chunks"
    __table_args__ = (
        CheckConstraint(one_of("kind", CHUNK_KINDS), name="kind"),
        UniqueConstraint("node_id", "kind", "seq"),
        Index(
            "ix_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index(
            "ix_chunks_text_fts",
            sql_text("to_tsvector('english', text)"),
            postgresql_using="gin",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=sql_text("gen_random_uuid()")
    )
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"))
    kind: Mapped[str]
    seq: Mapped[int]
    text: Mapped[str]
    locator: Mapped[dict[str, Any] | None]  # {"page": 4} or {"heading_path": ["Methods"]}
    token_count: Mapped[int | None]
    # A content chunk's own summary (the map step, P2-08): kept, so a long document's
    # summarising resumes where it stopped.
    summary: Mapped[str | None]
    # Both null until the chunk is embedded (P2-08); embedding_model makes a mix detectable.
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBED_DIM))
    embedding_model: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
