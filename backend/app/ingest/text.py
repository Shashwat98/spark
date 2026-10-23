"""The text a node is chunked from (P2-08, D-074).

- A link: what ingestion read from the page (`extracts`), then your own note under
  "Your note", if you wrote one.
- Anything else: its body.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Extract, Node


async def node_text(session: AsyncSession, node: Node) -> str:
    body = (node.body or "").strip()
    if node.type != "source":
        return body
    extract = await session.get(Extract, node.id)
    page = extract.text.strip() if extract else ""
    if page and body:
        return f"{page}\n\n## Your note\n\n{body}"
    return page or body
