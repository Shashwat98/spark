"""A link's preview for the capture sheet: title, source, year (P2-07, SCREENS §3.3, D-073).

Reads the page's metadata only (a small read, a 6 s limit), cached for an hour. Anything
that goes wrong gives an empty preview, and the sheet keeps the raw address: it never
waits on this to save.
"""

import time
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.ingest import fetch
from app.ingest.links import describe, site_of
from app.schemas.links import LinkPreviewOut, SuggestionStatsOut, SuggestionStatsRow
from app.services import suggestions
from app.services.errors import Invalid
from app.services.nodes import check_url, linkcapture_metadata

router = APIRouter(prefix="/links", tags=["links"])

CACHE_SECONDS = 3600.0
CACHE_SIZE = 200
_cache: dict[str, tuple[float, LinkPreviewOut]] = {}


@router.get("/preview")
async def preview(url: Annotated[str, Query(min_length=1, max_length=2048)]) -> LinkPreviewOut:
    url = url.strip()
    if "://" not in url:
        url = f"https://{url}"
    check_url(url)
    cached = _cache.get(url)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]
    meta = linkcapture_metadata(url)
    has_pdf = meta["kind"] == "pdf" or (meta["kind"] == "paper" and "arxiv_id" in meta)
    empty = LinkPreviewOut(url=url, kind=meta["kind"], site=site_of(url), found=False, pdf=has_pdf)
    try:
        info = await describe(url, meta["kind"], meta.get("arxiv_id"), full=False)
    except (fetch.FetchError, Invalid, ValueError):
        return empty
    result = LinkPreviewOut(
        url=url,
        kind=meta["kind"],
        found=bool(info.title),
        title=info.title,
        site=info.site or site_of(url),
        year=info.year,
        authors=info.authors[:5],
        pdf=has_pdf or info.status == "waiting_pdf",
    )
    if len(_cache) >= CACHE_SIZE:
        _cache.pop(next(iter(_cache)))
    _cache[url] = (time.monotonic(), result)
    return result


@router.get("/stats")
async def suggestion_stats(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SuggestionStatsOut:
    """Keep/dismiss per pair type, prompt version and model, for Settings' "Suggestion
    quality" page. Counted from the edges' current status."""
    rows = await suggestions.stats(session)
    return SuggestionStatsOut(rows=[SuggestionStatsRow(**row.as_json()) for row in rows])
