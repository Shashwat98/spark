"""`ingest_node`: read a capture (P2-07, D-073). No LLM.

- Thoughts (and any node that isn't a link): the body is the text, taken as it is.
- Links: `app.ingest.links.describe` reads the page (or arXiv, or YouTube's oEmbed). The
  text goes to `extracts`; title, site, authors, date and year go to the node's metadata,
  and the fetched title replaces the title only if the link had none (it was the URL).
- PDF links wait for P2-09: marked `waiting_pdf`, still unprocessed.
- A gone or refused page is parked with the site's answer; network trouble is retried.

The node is read, the page fetched outside any transaction, and the result saved only if
the capture hasn't changed meanwhile (an edit queues its own job). Saving it again is
harmless: ingestion is idempotent. Text, when there is some, queues `chunk_node` (P2-08).
"""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.dialects.postgresql import insert

from app.db import get_sessionmaker
from app.ingest import fetch
from app.ingest.links import LinkInfo, describe
from app.models import Extract, Node
from app.services import jobs as queue
from app.worker.handlers import JobContext, Park, Transient, handler


def _metadata_from(info: LinkInfo) -> dict[str, Any]:
    found: dict[str, Any] = {
        "site": info.site,
        "authors": info.authors or None,
        "published_at": info.published_at,
        "year": info.year,
        "abstract": info.abstract,
        "fetched_title": info.title,
    }
    return {k: v for k, v in found.items() if v not in (None, "", [])}


@handler("ingest_node", uses_llm=False)
async def ingest_node(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        seen = (node.type, node.body, node.source_url)
        kind = node.metadata_.get("kind")
        arxiv_id = node.metadata_.get("arxiv_id")

    info: LinkInfo | None = None
    if node.type == "source" and node.source_url:
        try:
            info = await describe(node.source_url, kind, arxiv_id, full=True)
        except fetch.Unreachable as exc:
            raise Transient(str(exc)) from exc
        except fetch.FetchError as exc:  # gone, refused, not a public address
            raise Park(str(exc)) from exc

    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id, with_for_update=True)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        if (node.type, node.body, node.source_url) != seen:
            return {"skipped": "changed"}  # the edit queued its own ingest
        status = info.status if info else "ok"
        metadata = dict(node.metadata_)
        if info is not None:
            metadata |= _metadata_from(info)
            if info.title and node.title == node.source_url:
                node.title = info.title[:300]
            if info.text:
                text = info.text.strip()
                values = {
                    "node_id": node_id,
                    "format": info.text_format,
                    "text": text,
                    "source_url": info.url,
                    "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
                    "char_count": len(text),
                    "fetched_at": datetime.now(UTC),
                }
                await session.execute(
                    insert(Extract)
                    .values(**values)
                    .on_conflict_do_update(index_elements=["node_id"], set_=values)
                )
        metadata["ingest"] = {"status": status, "at": datetime.now(UTC).isoformat()}
        metadata["processed"] = status != "waiting_pdf"
        node.metadata_ = metadata  # server-owned; updated_at stays the person's
        has_text = bool(node.body) or bool(info and info.text)
        if metadata["processed"] and has_text:
            await queue.enqueue(
                session,
                queue.JobSpec(
                    "chunk_node", {"node_id": str(node_id)}, dedupe_key=f"chunk_node:{node_id}"
                ),
            )
    chars = len(info.text) if info and info.text else len(seen[1] or "")
    return {"status": status, "chars": chars, "title": info.title if info else None}
