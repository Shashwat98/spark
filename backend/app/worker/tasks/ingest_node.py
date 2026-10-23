"""`ingest_node`: read a capture (P2-07, D-073; PDFs P2-09, D-075). No LLM.

- Thoughts (and any node that isn't a source): the body is the text, taken as it is.
- Links: `app.ingest.links.describe` reads the page (or arXiv, or YouTube's oEmbed). The
  text goes to `extracts`; title, site, authors, date and year go to the node's metadata,
  and the fetched title replaces the title only if the link had none (it was the URL).
- PDFs:
  - a PDF file captured on a device (a source without an address) waits for its upload
    (`waiting_file`, still unprocessed); the upload queues this job again;
  - a link to a PDF, or an arXiv paper with "Also save the PDF", is downloaded (50 MB at
    most) and kept as an attachment unless `save_pdf` is off. A paper whose PDF can't be
    had keeps its abstract;
  - pymupdf reads the PDF page by page into a `pdf` extract, and `metadata.pdf.pages`
    records the page count;
  - scanned pages (no text layer), a broken file or one over 50 MB are saved with that
    status and the job is parked with the reason.
- A gone or refused page is parked with the site's answer; network trouble is retried.

The node is read, the page fetched outside any transaction, and the result saved only if
the capture (or its stored PDF) hasn't changed meanwhile: an edit or an upload queues its
own job. Saving it again is harmless: ingestion is idempotent. Text, when there is some,
queues `chunk_node` (P2-08).
"""

import asyncio
import hashlib
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.postgresql import insert

from app.db import get_sessionmaker
from app.ingest import fetch
from app.ingest.links import LinkInfo, PdfTooBig, arxiv_pdf_url, describe, fetch_pdf
from app.ingest.pdf import NeedsOcr, NotAPdf, PdfText, read_pdf
from app.models import Extract, Node
from app.services import attachments
from app.services import jobs as queue
from app.services.errors import DomainError
from app.worker.handlers import JobContext, Park, Transient, handler

log = logging.getLogger(__name__)

# What a capture's ingestion depends on: a change to any of these while it runs means
# the result is stale (and the change queued its own job).
State = tuple[str, str | None, str | None, Any]


def _state(node: Node) -> State:
    return (node.type, node.body, node.source_url, node.metadata_.get("save_pdf"))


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


@dataclass
class PdfResult:
    text: PdfText | None = None
    download: bytes | None = None  # fetched by the laptop, to keep if wanted
    problem: str | None = None  # a status: needs_ocr, unreadable, too_big
    message: str | None = None  # why, for a person
    paper_fallback: bool = False  # an arXiv paper keeps its abstract instead


async def _read(source: bytes | Path) -> PdfResult:
    try:
        return PdfResult(text=await asyncio.to_thread(read_pdf, source))
    except NeedsOcr as exc:
        return PdfResult(problem="needs_ocr", message=str(exc))
    except NotAPdf as exc:
        return PdfResult(problem="unreadable", message=str(exc))


async def _download(url: str, *, paper: bool) -> PdfResult:
    """Fetch a link's PDF. Network trouble is retried; for a paper, anything else falls back
    to the abstract."""
    try:
        data = await fetch_pdf(url, arxiv=paper)
    except fetch.Unreachable as exc:
        raise Transient(str(exc)) from exc
    except PdfTooBig as exc:
        return PdfResult(problem="too_big", message=str(exc), paper_fallback=paper)
    except fetch.FetchError as exc:
        if paper:
            return PdfResult(problem="unreadable", message=str(exc), paper_fallback=True)
        raise Park(str(exc)) from exc
    result = await _read(data)
    result.download = data
    result.paper_fallback = paper and result.text is None
    return result


def _filename(node: Node, url: str) -> str:
    arxiv_id = node.metadata_.get("arxiv_id")
    if arxiv_id:
        return f"arXiv {arxiv_id}.pdf"
    name = url.rstrip("/").rsplit("/", 1)[-1].split("?")[0]
    return name if name.lower().endswith(".pdf") else f"{name or 'document'}.pdf"


def _keep(data: bytes) -> tuple[str, str] | None:
    """Write a downloaded PDF under DATA_DIR; None (with a warning) if it isn't set."""
    try:
        return attachments.write_download(data)
    except DomainError as exc:
        log.warning("A downloaded PDF wasn't kept: %s", exc.detail)
        return None


async def _save_extract(
    session: Any, node_id: uuid.UUID, fmt: str, text: str, url: str | None
) -> None:
    values = {
        "node_id": node_id,
        "format": fmt,
        "text": text,
        "source_url": url,
        "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "char_count": len(text),
        "fetched_at": datetime.now(UTC),
    }
    await session.execute(
        insert(Extract)
        .values(**values)
        .on_conflict_do_update(index_elements=["node_id"], set_=values)
    )


@handler("ingest_node", uses_llm=False)
async def ingest_node(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        seen = _state(node)
        kind = node.metadata_.get("kind")
        arxiv_id = node.metadata_.get("arxiv_id")
        save_pdf = node.metadata_.get("save_pdf")
        stored = await attachments.node_pdf(session, node_id)
        stored_id = stored.id if stored else None
        stored_path = attachments.stored_file(stored) if stored else None

    is_file = node.type == "source" and not node.source_url
    info: LinkInfo | None = None
    pdf: PdfResult | None = None
    if node.type == "source" and node.source_url:
        try:
            info = await describe(node.source_url, kind, arxiv_id, full=True)
        except fetch.Unreachable as exc:
            raise Transient(str(exc)) from exc
        except fetch.FetchError as exc:  # gone, refused, not a public address
            raise Park(str(exc)) from exc
        paper = kind == "paper" and isinstance(arxiv_id, str)
        wants_pdf = info.status == "waiting_pdf" or (paper and save_pdf is True)
        if wants_pdf and stored_path is not None:
            pdf = await _read(stored_path)
        elif wants_pdf:
            url = arxiv_pdf_url(arxiv_id) if paper and arxiv_id else info.url
            pdf = await _download(url, paper=paper)
    elif is_file and stored_path is not None:
        pdf = await _read(stored_path)

    # Keep a download unless the person said not to (a paper's PDF only when asked).
    kept: tuple[str, str] | None = None
    keep = save_pdf if save_pdf is not None else kind != "paper"
    if pdf is not None and pdf.download is not None and keep:
        kept = await asyncio.to_thread(_keep, pdf.download)

    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id, with_for_update=True)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        now_stored = await attachments.node_pdf(session, node_id)
        if _state(node) != seen or (now_stored.id if now_stored else None) != stored_id:
            return {"skipped": "changed"}  # the edit or the upload queued its own ingest

        metadata = {k: v for k, v in node.metadata_.items() if k != "pdf"}
        if info is not None:
            metadata |= _metadata_from(info)
            if info.title and node.title == node.source_url:
                node.title = info.title[:300]

        status: str = info.status if info else "ok"
        text_chars = 0
        if is_file and pdf is None:
            status = "waiting_file"
        elif pdf is not None and pdf.text is not None:
            status = "ok"
            extract = pdf.text.extract  # not stripped: form feeds number the pages
            await _save_extract(session, node_id, "pdf", extract, node.source_url)
            text_chars = len(extract)
            metadata["pdf"] = {"pages": pdf.text.page_count}
            if pdf.text.title and node.title == node.source_url:
                node.title = pdf.text.title[:300]
            if pdf.text.author and not metadata.get("authors"):
                metadata["authors"] = [pdf.text.author]
        elif pdf is not None and not pdf.paper_fallback:
            status = pdf.problem or "unreadable"
        elif info is not None and info.text:
            text = info.text.strip()
            await _save_extract(session, node_id, info.text_format, text, info.url)
            text_chars = len(text)

        if kept is not None and pdf is not None and pdf.download is not None:
            sha256, path = kept
            await attachments.keep_download(
                session,
                node,
                sha256=sha256,
                storage_path=path,
                size=len(pdf.download),
                filename=_filename(node, info.url if info else ""),
            )

        ingest: dict[str, Any] = {"status": status, "at": datetime.now(UTC).isoformat()}
        if pdf is not None and pdf.paper_fallback and pdf.message:
            ingest["pdf"] = pdf.message  # the paper kept its abstract
        metadata["ingest"] = ingest
        metadata["processed"] = status not in ("waiting_pdf", "waiting_file")
        node.metadata_ = metadata  # server-owned; updated_at stays the person's
        if metadata["processed"] and (node.body or text_chars):
            await queue.enqueue(
                session,
                queue.JobSpec(
                    "chunk_node", {"node_id": str(node_id)}, dedupe_key=f"chunk_node:{node_id}"
                ),
            )

    if pdf is not None and pdf.problem and not pdf.paper_fallback:
        raise Park(pdf.message or "Spark couldn't read the PDF.")
    result: dict[str, Any] = {
        "status": status,
        "chars": text_chars or len(seen[1] or ""),
        "title": info.title if info else None,
    }
    if pdf is not None and pdf.text is not None:
        result["pages"] = pdf.text.page_count
    return result
