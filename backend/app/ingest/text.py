"""The text a node is chunked from (P2-08, D-074; PDFs P2-09, D-075).

- A link: what ingestion read from the page (`extracts`), then your own note under
  "Your note", if you wrote one.
- A PDF (a file, or a link's PDF): its pages as (page number, text), then your note,
  which has no page.
- Anything else: its body.
"""

import hashlib

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.pdf import PAGE_BREAK, pages_of
from app.models import Extract, Node

Segments = str | list[tuple[int | None, str]]


def _note(body: str) -> str:
    return f"## Your note\n\n{body}"


async def node_text(session: AsyncSession, node: Node) -> Segments:
    body = (node.body or "").strip()
    if node.type != "source":
        return body
    extract = await session.get(Extract, node.id)
    if extract is not None and extract.format == "pdf":
        pages: list[tuple[int | None, str]] = list(pages_of(extract.text))
        if body:
            pages.append((None, _note(body)))
        return pages
    page = extract.text.strip() if extract else ""
    if page and body:
        return f"{page}\n\n{_note(body)}"
    return page or body


def fingerprint(segments: Segments) -> str:
    """A hash of the text, so the same text isn't chunked twice."""
    if isinstance(segments, str):
        text = segments
    else:
        text = PAGE_BREAK.join(f"{page or ''}\t{part}" for page, part in segments)
    return hashlib.sha256(text.encode()).hexdigest()
