"""`radar_fetch`: look for new papers for every idea's queries (P2-13, D-079). No LLM.

Queued nightly (the first chance after 03:00, by the worker) and by "Check for papers now"
in Settings (`POST /api/radar/run`). For each active query of a live idea, oldest run
first:

1. arXiv, then Semantic Scholar: up to PAPERS_PER_QUERY papers each, since the query last
   ran (FIRST_RUN_DAYS back the first time). arXiv requests are 3 s apart; Semantic
   Scholar's 1 s with a key, 3 s without. A 429 from Semantic Scholar leaves it out for
   the rest of the run; arXiv carries on.
2. New papers become suggested sources with their abstract as a chunk, and are embedded
   (`services/radar.store_papers`); the query's `last_run_at` moves on.

Then every idea with queries gets a `radar_match` job (after the embeddings, which run
first). If arXiv couldn't be reached for any query, the run is retried later.
"""

import logging
from datetime import UTC, datetime
from typing import Any

from app.db import get_sessionmaker
from app.ingest.fetch import FetchError, RateLimited
from app.models import RadarQuery
from app.radar import sources
from app.services import jobs as queue
from app.services import radar
from app.worker.handlers import JobContext, Transient, handler

log = logging.getLogger(__name__)


@handler("radar_fetch", uses_llm=False)
async def radar_fetch(ctx: JobContext) -> dict[str, Any]:
    now = datetime.now(UTC)
    async with get_sessionmaker()() as session:
        work = [
            (q.id, q.idea_node_id, q.query, q.last_run_at)
            for q in await radar.active_queries(session)
        ]

    found = new = 0
    arxiv_failed: list[str] = []
    s2_state = "ok"
    ideas = set()
    for query_id, idea_id, text, last_run in work:
        since = sources.since_date(last_run, now, radar.FIRST_RUN_DAYS)
        papers: list[sources.Paper] = []
        try:
            papers += await sources.search_arxiv(text, since, now.date(), radar.PAPERS_PER_QUERY)
        except FetchError as exc:
            arxiv_failed.append(f"{text}: {exc}")
            log.warning("arXiv didn't answer for %r: %s", text, exc)
            continue  # this query tries again next run, from the same date
        if s2_state == "ok":
            try:
                papers += await sources.search_semantic_scholar(text, since, radar.PAPERS_PER_QUERY)
            except RateLimited:
                s2_state = "rate_limited"
                log.info("Semantic Scholar asked to slow down; arXiv only for the rest of this run")
            except FetchError as exc:
                log.warning("Semantic Scholar didn't answer for %r: %s", text, exc)
        found += len(papers)
        async with get_sessionmaker()() as session, session.begin():
            query = await session.get(RadarQuery, query_id)
            if query is None or not query.active:
                continue
            new += await radar.store_papers(session, papers, query, now)
            query.last_run_at = now
        ideas.add(idea_id)

    if work and len(arxiv_failed) == len(work):
        raise Transient(f"arXiv couldn't be reached: {arxiv_failed[0]}")

    async with get_sessionmaker()() as session, session.begin():
        for idea_id in sorted(ideas, key=str):
            await queue.enqueue(session, radar.match_job(idea_id))
        await radar.write_state(
            session,
            last_run_at=now.isoformat(),
            trigger=ctx.input.get("trigger", "manual"),
            queries=len(work),
            papers_found=found,
            papers_new=new,
            semantic_scholar=s2_state,
            arxiv_failed=len(arxiv_failed),
        )
    return {
        "queries": len(work),
        "papers_found": found,
        "papers_new": new,
        "semantic_scholar": s2_state,
        "arxiv_failed": arxiv_failed,
    }
