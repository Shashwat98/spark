"""Where the research radar looks for papers (P2-13, ARCHITECTURE §8, D-079).

- **arXiv** (its API, Atom): papers submitted since a date, ranked by relevance to the
  query's words. Requests go through `ingest.links.arxiv_fetch`, at least 3 s apart.
- **Semantic Scholar** (Graph API, JSON): the same, by publication date. Requests are 1 s
  apart with `SEMANTIC_SCHOLAR_API_KEY`, 3 s without; a 429 raises `RateLimited`, and the
  radar leaves Semantic Scholar alone for the rest of that run.

Both return `Paper`s; nothing here touches the database. Every request names Spark and
`RADAR_CONTACT_EMAIL` in its User-Agent (`ingest.fetch`).
"""

import asyncio
import json
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime
from urllib.parse import urlencode

from app.config import get_settings
from app.ingest.fetch import fetch
from app.ingest.links import ATOM, arxiv_fetch, arxiv_pdf_url

ARXIV_NS = "{http://arxiv.org/schemas/atom}"
RESULT_BYTES = 2_000_000
SECONDS = 60.0
S2_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
S2_FIELDS = "title,abstract,authors,year,externalIds,url,publicationDate"
S2_GAP_WITH_KEY = 1.0
S2_GAP_WITHOUT_KEY = 3.0
# Words that only add noise to an OR'd arXiv search.
STOP_WORDS = frozenset(
    "a an and are as at be by for from how in into is it of on or than that the to vs with "
    "without can could does do what which".split()
)
_ARXIV_VERSION = re.compile(r"v\d+$")


@dataclass(frozen=True)
class Paper:
    source: str  # arxiv or semantic_scholar
    title: str
    abstract: str
    authors: list[str] = field(default_factory=list)
    published: str | None = None  # YYYY-MM-DD
    year: int | None = None
    arxiv_id: str | None = None
    doi: str | None = None
    s2_id: str | None = None
    url: str | None = None
    pdf_url: str | None = None


def _flat(text: str | None) -> str:
    return " ".join((text or "").split())


def arxiv_search_query(query: str, since: date, until: date) -> str:
    """The query's words OR'd (relevance ranks papers with more of them first), limited
    to papers submitted between the two dates."""
    words = [w for w in re.findall(r"[\w-]+", query.lower()) if w not in STOP_WORDS]
    terms = " OR ".join(f"all:{w}" for w in dict.fromkeys(words)) or "all:*"
    span = f"submittedDate:[{since:%Y%m%d}0000 TO {until:%Y%m%d}2359]"
    return f"({terms}) AND {span}"


def parse_arxiv(body: bytes) -> list[Paper]:
    papers = []
    for entry in ET.fromstring(body).findall(f"{ATOM}entry"):
        link = entry.findtext(f"{ATOM}id") or ""
        arxiv_id = _ARXIV_VERSION.sub("", link.rsplit("/abs/", 1)[-1]) if "/abs/" in link else None
        title, abstract = (
            _flat(entry.findtext(f"{ATOM}title")),
            _flat(entry.findtext(f"{ATOM}summary")),
        )
        if not arxiv_id or not title or not abstract:
            continue
        published = (entry.findtext(f"{ATOM}published") or "")[:10] or None
        papers.append(
            Paper(
                source="arxiv",
                title=title,
                abstract=abstract,
                authors=[_flat(a.findtext(f"{ATOM}name")) for a in entry.findall(f"{ATOM}author")],
                published=published,
                year=int(published[:4]) if published else None,
                arxiv_id=arxiv_id,
                doi=_flat(entry.findtext(f"{ARXIV_NS}doi")) or None,
                url=f"https://arxiv.org/abs/{arxiv_id}",
                pdf_url=arxiv_pdf_url(arxiv_id),
            )
        )
    return papers


async def search_arxiv(query: str, since: date, until: date, limit: int) -> list[Paper]:
    params = {
        "search_query": arxiv_search_query(query, since, until),
        "sortBy": "relevance",
        "max_results": limit,
    }
    fetched = await arxiv_fetch(
        f"https://export.arxiv.org/api/query?{urlencode(params)}",
        max_bytes=RESULT_BYTES,
        seconds=SECONDS,
    )
    return parse_arxiv(fetched.body)[:limit]


def parse_semantic_scholar(body: bytes) -> list[Paper]:
    papers = []
    for item in json.loads(body).get("data") or []:
        title, abstract = _flat(item.get("title")), _flat(item.get("abstract"))
        if not title or not abstract:
            continue  # no abstract: nothing to match an idea against
        ids = item.get("externalIds") or {}
        arxiv_id = ids.get("ArXiv")
        papers.append(
            Paper(
                source="semantic_scholar",
                title=title,
                abstract=abstract,
                authors=[_flat(a.get("name")) for a in item.get("authors") or [] if a.get("name")],
                published=item.get("publicationDate"),
                year=item.get("year"),
                arxiv_id=arxiv_id,
                doi=ids.get("DOI"),
                s2_id=item.get("paperId"),
                url=f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else item.get("url"),
                pdf_url=arxiv_pdf_url(arxiv_id) if arxiv_id else None,
            )
        )
    return papers


_s2_lock = asyncio.Lock()
_s2_last = 0.0


async def search_semantic_scholar(query: str, since: date, limit: int) -> list[Paper]:
    """Raises `RateLimited` on a 429, so the caller can stop asking for this run."""
    global _s2_last
    key = get_settings().semantic_scholar_api_key
    headers = {"Accept": "application/json"} | (
        {"x-api-key": key.get_secret_value()} if key else {}
    )
    params = {
        "query": query,
        "limit": limit,
        "fields": S2_FIELDS,
        "publicationDateOrYear": f"{since:%Y-%m-%d}:",
    }
    async with _s2_lock:
        gap = S2_GAP_WITH_KEY if key else S2_GAP_WITHOUT_KEY
        wait = gap - (time.monotonic() - _s2_last)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            fetched = await fetch(
                f"{S2_SEARCH}?{urlencode(params)}",
                max_bytes=RESULT_BYTES,
                seconds=SECONDS,
                headers=headers,
            )
        finally:
            _s2_last = time.monotonic()
    return parse_semantic_scholar(fetched.body)[:limit]


def since_date(last_run: datetime | None, now: datetime, first_days: int) -> date:
    """Papers since the query last ran, or `first_days` back the first time."""
    if last_run is not None:
        return last_run.date()
    return date.fromordinal(now.date().toordinal() - first_days)
