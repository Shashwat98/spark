"""The research radar's real run (P2-13, D-079), on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"; $env:DATA_DIR = "<a scratch folder>"
    uv run python -u scripts/radar_eval.py

1. Seeds the casual ideas in tests/evals/corpus/research_form.json and writes their research
   forms (the real `research_form` job), as the merged worker would.
2. Queues the radar the way the worker does at night (`radar_if_due`), then runs it for
   real: arXiv and Semantic Scholar, the abstracts' embeddings, and the `radar_judge`.
3. Writes docs/evals/radar-results.md: every match with its reason, every judged paper,
   and the requests made and how long they took (arXiv at least 3 s apart).

`--match-only` skips the search and only judges again what was found. Refuses to run
unless the database name ends in `_e2e`.
"""

import argparse
import asyncio
import json
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import func, make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import Job, LinkSuggestion, Node
from app.services import radar
from scripts.chat_eval import drain, worker
from scripts.research_form_eval import EVAL as IDEAS
from scripts.research_form_eval import PIPELINE, seed

REPO = Path(__file__).resolve().parents[2]
REPORT = REPO / "docs" / "evals" / "radar-results.md"


async def report(model: str | None, fetch_seconds: float | None) -> str:
    async with get_sessionmaker()() as session:
        state = await radar.read_state(session)
        found = await radar.matches(session)
        papers = await session.scalar(
            select(func.count()).select_from(Node).where(Node.metadata_.has_key("radar"))
        )
        rows = list(
            await session.scalars(
                select(LinkSuggestion)
                .where(LinkSuggestion.prompt_name == "radar_judge")
                .order_by(LinkSuggestion.node_id, LinkSuggestion.similarity.desc())
            )
        )
        titles = {n.id: n.title for n in await session.scalars(select(Node))}
        jobs = list(
            await session.scalars(
                select(Job).where(
                    Job.kind == "radar_match", Job.status == "done", Job.prompt_name.is_not(None)
                )
            )
        )
    times = [
        (j.finished_at - j.started_at).total_seconds()
        for j in jobs
        if j.finished_at and j.started_at
    ]
    queries = state.get("queries") or 0
    lines = [
        "# Research radar run (P2-13)",
        "",
        f"Run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC with `{model}` on a throwaway database, by"
        " `backend/scripts/radar_eval.py`: the ideas in"
        " `tests/evals/corpus/research_form.json`, their research forms, then one nightly"
        " radar run against the real arXiv and Semantic Scholar.",
        "",
        "## Summary",
        "",
        f"- **Queries searched:** {queries} (`{state.get('trigger')}` run), up to"
        f" {radar.PAPERS_PER_QUERY} papers per query from each source, since"
        f" {radar.FIRST_RUN_DAYS} days back.",
        f"- **Papers:** {state.get('papers_found')} found, {papers} kept as suggestions"
        f" (new: {state.get('papers_new')}); Semantic Scholar: {state.get('semantic_scholar')};"
        f" arXiv failures: {state.get('arxiv_failed')}.",
        f"- **Searching took** {fetch_seconds:.0f} s"
        + (f" (≥ {3 * queries} s for arXiv alone at 3 s apart)." if queries else ".")
        if fetch_seconds is not None
        else "- **Searching:** not run this time (`--match-only`).",
        f"- **Judged:** {len(rows)} paper–idea pairs, {sum(r.related for r in rows)} related;"
        f" **{len(found)} matches** (at most {radar.MATCHES_PER_RUN} per idea).",
        f"- **Judge time per idea:** median {statistics.median(times):.0f} s,"
        f" max {max(times):.0f} s."
        if times
        else "- **Judge time:** no judged ideas.",
        "",
        "## Matches",
        "",
    ]
    for m in found:
        meta = m.paper.metadata_
        lines += [
            f"- **{m.idea.title}** ← {m.paper.title}"
            f" ({meta.get('year') or '?'}, {meta['radar'].get('source')})",
            f"  - Matches your idea: {m.edge.reason}",
            f"  - {m.paper.source_url}",
        ]
    if not found:
        lines.append("None.")
    lines += [
        "",
        "## Every judged pair",
        "",
        "| Idea | Paper | Sim. | Judge | Score | Reason |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        mark = "**" if r.edge_id else ""
        verdict = f"{'related' if r.related else 'no'}, {r.strength}"
        score = "" if r.score is None else f"{r.score:.2f}"
        reason = (r.reason or "").replace("|", "/")
        lines.append(
            f"| {titles.get(r.node_id)} | {mark}{titles.get(r.candidate_id)}{mark} |"
            f" {r.similarity:.2f} | {verdict} | {score} | {reason} |"
        )
    return "\n".join(lines) + "\n"


async def main(args: argparse.Namespace) -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing to run against {database!r}: use a throwaway *_e2e database.")
        return 2
    fetch_seconds = None
    try:
        if not args.match_only:
            spec = json.loads(IDEAS.read_text(encoding="utf-8"))
            print(f"Seeded {await seed(spec['ideas'])} idea(s); writing research forms…")
            await drain(*PIPELINE)
            w = worker("radar_fetch")
            queued = await w.radar_if_due()
            await w.close()
            print(f"Nightly run queued: {queued}. Searching arXiv and Semantic Scholar…")
            started = time.monotonic()
            await drain("radar_fetch")
            fetch_seconds = time.monotonic() - started
        print("Embedding abstracts and judging…")
        await drain("embed_node", "radar_match")
        REPORT.write_text(
            await report(get_settings().llm_model, fetch_seconds), encoding="utf-8", newline="\n"
        )
        print(f"Wrote {REPORT.relative_to(REPO)}")
    finally:
        await get_engine().dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--match-only", action="store_true", help="skip searching; judge again")
    sys.exit(asyncio.run(main(parser.parse_args())))
