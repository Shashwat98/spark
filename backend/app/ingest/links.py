"""What a link is: title, source, year, authors, and (for ingestion) its text (P2-07, D-073).

One function, `describe`, serves both the capture sheet's preview (metadata only, a small
read and a short timeout) and ingestion (the whole text, a bigger read):

- arXiv papers: the arXiv API gives title, authors, date and abstract; the abstract is the
  text. Requests are spaced at least 3 s apart (arXiv's guidance).
- YouTube: oEmbed gives the title and channel; there's no text to read.
- PDF links: `waiting_pdf`; ingestion downloads the PDF with `fetch_pdf` (P2-09), which
  also fetches an arXiv paper's PDF for "Also save the PDF".
- Other pages: trafilatura reads the main text as Markdown, plus title, site, author and
  date. Plain text and Markdown pages are taken as they are.
"""

import asyncio
import json
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import quote, urlsplit

import trafilatura

from app.ingest.fetch import Fetched, FetchError, Gone, Refused, fetch
from app.models.ingest import MAX_ATTACHMENT_BYTES

Status = Literal["ok", "no_text", "metadata_only", "waiting_pdf"]

PREVIEW_BYTES = 1_000_000
PREVIEW_TIMEOUT = 6.0
INGEST_BYTES = 5_000_000
INGEST_TIMEOUT = 30.0
PDF_TIMEOUT = 120.0  # up to 50 MB
ARXIV_GAP_SECONDS = 3.0
ATOM = "{http://www.w3.org/2005/Atom}"
_YEAR = re.compile(r"\b(1[89]\d\d|2\d\d\d)\b")
_TEXT_TYPES = {"text/plain", "text/markdown", "text/x-markdown"}
_HTML_TYPES = {"text/html", "application/xhtml+xml"}


@dataclass
class LinkInfo:
    status: Status
    url: str
    title: str | None = None
    site: str | None = None
    authors: list[str] = field(default_factory=list)
    published_at: str | None = None  # ISO date, as precise as the source gives
    abstract: str | None = None
    text: str | None = None  # the readable text (ingestion only)
    text_format: Literal["markdown", "text"] = "markdown"

    @property
    def year(self) -> int | None:
        match = _YEAR.search(self.published_at or "")
        return int(match.group(1)) if match else None


def site_of(url: str) -> str:
    host = (urlsplit(url).hostname or "").removeprefix("www.").removeprefix("m.")
    return host


# ---------------------------------------------------------------- arXiv

_arxiv_lock = asyncio.Lock()
_arxiv_last = 0.0


async def _arxiv_fetch(url: str, *, max_bytes: int, seconds: float) -> Fetched:
    """Fetch from arXiv, at least ARXIV_GAP_SECONDS after the last request there."""
    global _arxiv_last
    async with _arxiv_lock:
        wait = ARXIV_GAP_SECONDS - (time.monotonic() - _arxiv_last)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            return await fetch(url, max_bytes=max_bytes, seconds=seconds)
        finally:
            _arxiv_last = time.monotonic()


def arxiv_pdf_url(arxiv_id: str) -> str:
    return f"https://arxiv.org/pdf/{quote(arxiv_id)}"


async def arxiv_paper(arxiv_id: str, *, seconds: float) -> LinkInfo:
    url = f"https://export.arxiv.org/api/query?id_list={quote(arxiv_id)}"
    fetched = await _arxiv_fetch(url, max_bytes=PREVIEW_BYTES, seconds=seconds)
    entry = ET.fromstring(fetched.body).find(f"{ATOM}entry")
    title = entry.findtext(f"{ATOM}title") if entry is not None else None
    if entry is None or not title or entry.find(f"{ATOM}id") is None:
        raise Gone(f"arXiv has no paper {arxiv_id}.")
    abstract = " ".join((entry.findtext(f"{ATOM}summary") or "").split())
    return LinkInfo(
        status="ok" if abstract else "metadata_only",
        url=f"https://arxiv.org/abs/{arxiv_id}",
        title=" ".join(title.split()),
        site="arXiv",
        authors=[
            " ".join((a.findtext(f"{ATOM}name") or "").split())
            for a in entry.findall(f"{ATOM}author")
        ],
        published_at=(entry.findtext(f"{ATOM}published") or "")[:10] or None,
        abstract=abstract or None,
        text=abstract or None,
        text_format="text",
    )


# ---------------------------------------------------------------- YouTube


async def youtube_video(url: str, *, seconds: float) -> LinkInfo:
    oembed = f"https://www.youtube.com/oembed?format=json&url={quote(url, safe='')}"
    fetched = await fetch(oembed, max_bytes=PREVIEW_BYTES, seconds=seconds)
    data = json.loads(fetched.body)
    author = data.get("author_name")
    return LinkInfo(
        status="metadata_only",
        url=url,
        title=(data.get("title") or "").strip() or None,
        site="YouTube",
        authors=[author] if author else [],
    )


# ---------------------------------------------------------------- web pages


def read_page(fetched: Fetched, *, with_text: bool) -> LinkInfo:
    if fetched.content_type == "application/pdf":
        return LinkInfo(status="waiting_pdf", url=fetched.url, site=site_of(fetched.url))
    raw = fetched.body.decode("utf-8", errors="replace")
    if fetched.content_type in _TEXT_TYPES:
        text = raw.strip()
        return LinkInfo(
            status="ok" if text else "no_text",
            url=fetched.url,
            site=site_of(fetched.url),
            text=(text or None) if with_text else None,
            text_format="markdown" if "markdown" in fetched.content_type else "text",
        )
    if fetched.content_type not in _HTML_TYPES and fetched.content_type:
        return LinkInfo(status="no_text", url=fetched.url, site=site_of(fetched.url))
    meta = trafilatura.bare_extraction(raw, url=fetched.url, with_metadata=True)
    page_text: str | None = None
    if with_text:
        page_text = trafilatura.extract(
            raw, url=fetched.url, output_format="markdown", include_comments=False
        )
    title = (getattr(meta, "title", None) or "").strip() or None if meta is not None else None
    author = getattr(meta, "author", None) if meta is not None else None
    return LinkInfo(
        status="ok" if (page_text or not with_text) else "no_text",
        url=fetched.url,
        title=title,
        site=(getattr(meta, "sitename", None) if meta is not None else None)
        or site_of(fetched.url),
        authors=[a.strip() for a in author.split(";") if a.strip()] if author else [],
        published_at=getattr(meta, "date", None) if meta is not None else None,
        abstract=getattr(meta, "description", None) if meta is not None else None,
        text=page_text or None,
    )


# ---------------------------------------------------------------- PDFs (P2-09)


class PdfTooBig(FetchError):
    """Over the 50 MB attachment limit (D-066)."""


async def fetch_pdf(url: str, *, arxiv: bool = False) -> bytes:
    """Download a PDF of at most 50 MB. Raises a FetchError (PdfTooBig, or Refused if what
    came back isn't a PDF)."""
    get = _arxiv_fetch if arxiv else fetch
    fetched = await get(url, max_bytes=MAX_ATTACHMENT_BYTES, seconds=PDF_TIMEOUT)
    if fetched.truncated:
        raise PdfTooBig("The PDF is over 50 MB, so Spark keeps the link only.")
    if b"%PDF-" not in fetched.body[:1024]:
        raise Refused("The address didn't give Spark a PDF.")
    return fetched.body


async def describe(url: str, kind: str | None, arxiv_id: str | None, *, full: bool) -> LinkInfo:
    """What a link is. `full` reads its whole text (ingestion); otherwise metadata only."""
    seconds = INGEST_TIMEOUT if full else PREVIEW_TIMEOUT
    if kind == "paper" and arxiv_id:
        return await arxiv_paper(arxiv_id, seconds=seconds)
    if kind == "video" and site_of(url) in ("youtube.com", "youtu.be", "music.youtube.com"):
        return await youtube_video(url, seconds=seconds)
    if kind == "pdf":
        return LinkInfo(status="waiting_pdf", url=url, site=site_of(url))
    fetched = await fetch(url, max_bytes=INGEST_BYTES if full else PREVIEW_BYTES, seconds=seconds)
    return read_page(fetched, with_text=full)
