"""`[[wikilinks]]` in a node's body become `mentions` edges (P2-06, D-072).

Both the laptop and the device derive these edges from the body, the same way:

- `parse` finds the links (`[[Title]]`, `[[Title|label]]`, `[[Title#Section]]`), ignoring
  code spans and fenced code. `normalise` makes titles comparable (case and spacing).
- A link resolves to the live node with that title (not deleted, not a radar suggestion),
  the oldest if several share it, and never to the note itself.
- The edge's id is `mention_edge_id(src, dst)`, a UUIDv5, so the laptop and a device that
  derived the same link offline write the same row and never duplicate it. Its timestamps
  are the save that caused it, so both copies match exactly.
- Unresolved titles are remembered in `metadata.unresolved_links` (normalised), so a page
  created later with that title links up.

`frontend/src/lib/wikilinks.ts` mirrors this; `wikilinks.cases.json` holds cases both check.
"""

import re
import unicodedata
import uuid
from collections.abc import Iterable
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Edge, Node

# Fixed: changing it would give every existing mention a new id.
MENTIONS_NAMESPACE = uuid.UUID("6f1d3c52-8a4e-4c0b-9b7e-2f5a1d0c9e31")
LAPTOP = "laptop"

_FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.MULTILINE | re.DOTALL)
_CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1", re.DOTALL)
_LINK = re.compile(r"\[\[([^\[\]|#\n]+)(?:#[^\[\]|\n]*)?(?:\|[^\[\]\n]*)?\]\]")
_SPACE = re.compile(r"\s+")


def normalise(title: str) -> str:
    """Comparable form of a title: NFC, spacing collapsed, lower case."""
    return _SPACE.sub(" ", unicodedata.normalize("NFC", title)).strip().lower()


def parse(body: str | None) -> list[str]:
    """The titles linked in a body, as written, first occurrence of each, in order."""
    if not body:
        return []
    text = _CODE_SPAN.sub("", _FENCE.sub("", body))
    seen: set[str] = set()
    titles = []
    for match in _LINK.finditer(text):
        title = _SPACE.sub(" ", match.group(1)).strip()
        key = normalise(title)
        if key and key not in seen:
            seen.add(key)
            titles.append(title)
    return titles


def mention_edge_id(src: uuid.UUID | str, dst: uuid.UUID | str) -> uuid.UUID:
    return uuid.uuid5(MENTIONS_NAMESPACE, f"{str(src).lower()}>{str(dst).lower()}")


def _linkable(node: Node) -> bool:
    return node.deleted_at is None and node.status != "suggested"


async def resolve(
    session: AsyncSession, titles: Iterable[str], exclude: uuid.UUID
) -> dict[str, uuid.UUID]:
    """Normalised title → the node it links to (the oldest live one with that title)."""
    wanted = {normalise(t) for t in titles} - {""}
    if not wanted:
        return {}
    candidates = await session.scalars(
        select(Node)
        .where(Node.deleted_at.is_(None), Node.status != "suggested", Node.id != exclude)
        .order_by(Node.created_at, Node.id)
    )
    found: dict[str, uuid.UUID] = {}
    for node in candidates:
        key = normalise(node.title)
        if key in wanted and key not in found:
            found[key] = node.id
    return found


async def relink(session: AsyncSession, node: Node, at: datetime) -> None:
    """Make `node`'s mentions edges match its body. `at` stamps any edge written."""
    titles = parse(node.body) if _linkable(node) else []
    targets = await resolve(session, titles, exclude=node.id)
    unresolved = sorted({normalise(t) for t in titles} - set(targets))
    wanted = {mention_edge_id(node.id, dst): dst for dst in set(targets.values())}

    current = {
        e.id: e
        for e in await session.scalars(
            select(Edge).where(Edge.src == node.id, Edge.type == "mentions")
        )
    }
    for edge_id, dst in wanted.items():
        edge = current.get(edge_id)
        if edge is None:
            session.add(
                Edge(
                    id=edge_id,
                    src=node.id,
                    dst=dst,
                    type="mentions",
                    status="manual",
                    created_at=at,
                    updated_at=at,
                    origin_device=node.origin_device or LAPTOP,
                )
            )
        elif edge.deleted_at is not None:
            edge.deleted_at = None
            edge.updated_at = max(at, edge.updated_at)
    for edge_id, edge in current.items():
        if edge_id not in wanted and edge.deleted_at is None:
            edge.deleted_at = max(at, edge.updated_at)
            edge.updated_at = edge.deleted_at

    if node.metadata_.get("unresolved_links", []) != unresolved:
        metadata = dict(node.metadata_)
        if unresolved:
            metadata["unresolved_links"] = unresolved
        else:
            metadata.pop("unresolved_links", None)
        node.metadata_ = metadata
    await session.flush()


async def after_node_saved(
    session: AsyncSession, node: Node, *, created: bool, changed: Iterable[str], at: datetime
) -> None:
    """Keep every mention right after a node is created, edited, renamed or deleted."""
    changed = set(changed)
    if created or changed & {"body", "deleted_at", "status"}:
        await relink(session, node, at)
    if not (created or changed & {"title", "deleted_at", "status"}):
        return
    # Notes whose links may now point here (a new or renamed title), or away from here
    # (a rename or delete): relink each of them.
    key = normalise(node.title)
    others = await session.scalars(
        select(Node).where(
            Node.deleted_at.is_(None),
            Node.id != node.id,
            or_(
                Node.metadata_["unresolved_links"].contains([key]),
                Node.id.in_(
                    select(Edge.src).where(
                        Edge.dst == node.id, Edge.type == "mentions", Edge.deleted_at.is_(None)
                    )
                ),
            ),
        )
    )
    for other in list(others):
        await relink(session, other, at)
