"""Nodes: every type (P1-07, P2-06, D-072); captures are stored unprocessed (D-022).

Nothing here fetches or processes anything. `metadata` is set by the server:
`processed: false`, plus for links the kind of URL (and the arXiv id) read from the URL
itself, which Phase 2's processing and SCREENS §3.4's share pre-fill rely on, and the
unresolved [[links]] (services/wikilinks.py).

- Journal entries are private unless said otherwise; other nodes aren't.
- A node can change type among note, idea, topic and person; other types stay as made.
- `suggested` belongs to the laptop (the radar's papers, Distill's proposals): a device can
  keep one (active) or archive it, and put back one it kept, but never make anything else
  suggested.
"""

import re
import uuid
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Area, Node
from app.schemas.nodes import NodeCreate, NodePatch
from app.services import wikilinks
from app.services.common import get_live, insert, now, stamps, tombstone
from app.services.errors import Invalid

TITLE_LENGTH = 120
# Types a node may switch between ("Change type" on a page, SCREENS §6.2).
CHANGEABLE_TYPES = {"note", "idea", "topic", "person"}
PRIVATE_BY_DEFAULT = {"journal_entry"}


def default_private(node_type: str, private: bool | None) -> bool:
    return node_type in PRIVATE_BY_DEFAULT if private is None else private


def check_type_change(old: str, new: str) -> None:
    if new != old and not {old, new} <= CHANGEABLE_TYPES:
        raise Invalid("A note, idea, topic or person can change type; other nodes keep theirs.")


def check_status(new: str, old: str | None, *, resuggestable: bool = False) -> None:
    """Only the laptop suggests nodes; a device may put back a radar paper or a Distill
    proposal it kept (Undo of Keep, D-082, D-086)."""
    if new == "suggested" and old != "suggested" and not resuggestable:
        raise Invalid("Only the research radar suggests papers.")


_ARXIV_ID = re.compile(r"/(?:abs|pdf)/([^/?#]+?)(?:v\d+)?(?:\.pdf)?/?$")


def check_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise Invalid("A link needs a full web address starting with http:// or https://.")
    return url


def linkcapture_metadata(url: str) -> dict[str, Any]:
    """What can be told from the URL alone, without fetching it."""
    parts = urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.").removeprefix("m.")
    if host in ("youtube.com", "youtu.be", "music.youtube.com"):
        return {"kind": "video"}
    if host in ("arxiv.org", "export.arxiv.org"):
        match = _ARXIV_ID.search(parts.path)
        return {"kind": "paper"} | ({"arxiv_id": match.group(1)} if match else {})
    if parts.path.lower().endswith(".pdf"):
        return {"kind": "pdf"}
    return {"kind": "web"}


def derive_title(body: str | None, source_url: str | None) -> str:
    """The body's first non-empty line (without a markdown heading mark), or the URL."""
    for line in (body or "").splitlines():
        text = line.strip().lstrip("#").strip()
        if text:
            return text if len(text) <= TITLE_LENGTH else text[: TITLE_LENGTH - 1] + "…"
    if source_url:
        return source_url[:TITLE_LENGTH]
    raise Invalid("A thought needs some text.")


def check_capture_fields(node_type: str, source_url: str | None) -> str | None:
    """A source is a link (with its address) or a file such as a PDF (none, P2-09)."""
    if node_type == "source":
        return check_url(source_url) if source_url is not None else None
    if source_url is not None:
        raise Invalid("Only links have a source_url.")
    return None


def check_file_title(
    node_type: str, source_url: str | None, title: str | None, body: str | None
) -> None:
    """A file (a source without an address) has nothing to take a title from but its note."""
    if node_type == "source" and source_url is None and not title and not (body or "").strip():
        raise Invalid("A PDF needs a title, such as its file name.")


def check_source_change(old_url: str | None, new_url: str | None) -> None:
    """A link stays a link and a file stays a file (P2-09)."""
    if (old_url is None) != (new_url is None):
        raise Invalid("A link keeps a web address, and a PDF can't gain one.")


async def _check_area(session: AsyncSession, area_id: uuid.UUID | None) -> None:
    if area_id is not None:
        area = await session.get(Area, area_id)
        if area is None or area.deleted_at is not None:
            raise Invalid(f"Area {area_id} doesn't exist.")


# What ingestion reads: changing any of these makes a capture unprocessed again (D-073).
INGEST_FIELDS = frozenset({"body", "source_url", "type"})
# What ingestion learned from a link's page; dropped when the address changes.
LINK_FIELDS = (
    "site", "authors", "published_at", "year", "abstract", "fetched_title", "ingest", "pdf",
    "reading",
)  # fmt: skip
# Metadata a device may set (everything else is the laptop's): on a link to a paper or a
# PDF, whether to keep the PDF ("Also save the PDF", SCREENS §3.3, P2-09).
DEVICE_METADATA = ("save_pdf",)


def capture_metadata(
    node_type: str,
    source_url: str | None,
    current: dict[str, Any],
    *,
    content_changed: bool = True,
    url_changed: bool = False,
    save_pdf: bool | None = None,
) -> dict[str, Any]:
    """The server-owned metadata after a save. Only a change ingestion reads unprocesses it."""
    metadata = {k: v for k, v in current.items() if k not in ("kind", "arxiv_id")}
    if url_changed:
        for key in LINK_FIELDS:
            metadata.pop(key, None)
    if save_pdf is not None and metadata.get("save_pdf") != save_pdf:
        metadata["save_pdf"] = save_pdf
        content_changed = True  # read again, to fetch (or stop keeping) the PDF
    if content_changed or "processed" not in metadata:
        metadata["processed"] = False  # ingestion (P2-07) processes it again (D-022)
    if node_type == "source":
        # A source without an address is a file: a PDF until other files arrive (P2-09).
        metadata |= linkcapture_metadata(source_url) if source_url else {"kind": "pdf"}
    return metadata


# ---------------------------------------------------------------- CRUD


async def list_nodes(
    session: AsyncSession,
    *,
    node_type: str | None = None,
    area_id: uuid.UUID | None = None,
    status: str = "active",
    limit: int = 200,
) -> Sequence[Node]:
    """Live nodes, newest first."""
    query = select(Node).where(Node.deleted_at.is_(None), Node.status == status)
    if node_type is not None:
        query = query.where(Node.type == node_type)
    if area_id is not None:
        query = query.where(Node.area_id == area_id)
    return (await session.scalars(query.order_by(Node.created_at.desc()).limit(limit))).all()


async def get_node(session: AsyncSession, node_id: uuid.UUID) -> Node:
    return await get_live(session, Node, node_id)


async def create_node(session: AsyncSession, body: NodeCreate) -> Node:
    source_url = check_capture_fields(body.type, body.source_url)
    check_file_title(body.type, source_url, body.title, body.body)
    await _check_area(session, body.area_id)
    text = body.body.strip() if body.body else None
    node = Node(
        **stamps(body),
        type=body.type,
        title=body.title or derive_title(text, source_url),
        body=text or None,
        metadata_=capture_metadata(body.type, source_url, {}),
        area_id=body.area_id,
        private=default_private(body.type, body.private),
        source_url=source_url,
        status="active",
    )
    await insert(session, node)
    await wikilinks.after_node_saved(session, node, created=True, changed=(), at=node.updated_at)
    return node


async def update_node(session: AsyncSession, node_id: uuid.UUID, patch: NodePatch) -> Node:
    node = await get_live(session, Node, node_id)
    changes = patch.changes()

    new_type = changes.get("type", node.type)
    check_type_change(node.type, new_type)
    if "source_url" in changes or new_type != node.type:
        changes["source_url"] = check_capture_fields(
            new_type, changes.get("source_url", node.source_url)
        )
        if node.type == "source" == new_type:
            check_source_change(node.source_url, changes["source_url"])
    if "area_id" in changes:
        await _check_area(session, changes["area_id"])
    if "body" in changes and changes["body"] is not None:
        changes["body"] = changes["body"].strip() or None

    changed = {field for field, value in changes.items() if getattr(node, field) != value}
    for field, value in changes.items():
        setattr(node, field, value)
    node.metadata_ = capture_metadata(
        node.type,
        node.source_url,
        node.metadata_,
        content_changed=bool(changed & INGEST_FIELDS),
        url_changed="source_url" in changed,
    )
    node.updated_at = patch.updated_at or now()
    await session.flush()
    await wikilinks.after_node_saved(
        session, node, created=False, changed=changed, at=node.updated_at
    )
    return node


async def delete_node(session: AsyncSession, node_id: uuid.UUID) -> None:
    await tombstone(session, Node, node_id)
    node = await session.get(Node, node_id)
    assert node is not None
    await wikilinks.after_node_saved(
        session, node, created=False, changed={"deleted_at"}, at=node.updated_at
    )
