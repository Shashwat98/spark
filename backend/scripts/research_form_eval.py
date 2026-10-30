"""The research-form eval (P2-12, D-078), against the real Ollama on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"; $env:DATA_DIR = "<a scratch folder>"
    uv run python -u scripts/research_form_eval.py

1. Seeds the ideas in tests/evals/corpus/research_form.json, once.
2. Runs ingestion, chunking, the real `research_form` job and embedding.
3. Scores each form: how many of the idea's expected terms it uses (in a term, the core
   question or a query), and whether every query found papers on arXiv (its API, 3 s
   apart, the top 3 by relevance, each query's words OR'd). The radar's own searching is
   P2-13; this only checks the queries are usable.
4. Writes docs/evals/research_form-results.md.

`--rewrite` forgets the forms first and writes them again. `--rescore` only rewrites the
report (asking arXiv again). Refuses to run unless the database name ends in `_e2e`.
"""

import argparse
import asyncio
import json
import statistics
import sys
import uuid
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete, make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.ingest.fetch import FetchError
from app.ingest.links import ATOM, arxiv_fetch
from app.models import Chunk, Job, Node, RadarQuery
from app.schemas.nodes import NodeCreate
from app.services import jobs as queue
from app.services import research_forms
from app.services.nodes import create_node
from scripts.chat_eval import drain

REPO = Path(__file__).resolve().parents[2]
EVAL = REPO / "backend" / "tests" / "evals" / "corpus" / "research_form.json"
REPORT = REPO / "docs" / "evals" / "research_form-results.md"
PIPELINE = ("ingest_node", "chunk_node", "research_form", "embed_node")


async def seed(ideas: list[dict[str, Any]]) -> int:
    added = 0
    async with get_sessionmaker()() as session, session.begin():
        for item in ideas:
            exists = await session.scalar(
                select(Node.id).where(Node.body == item["body"], Node.deleted_at.is_(None))
            )
            if exists:
                continue
            await create_node(
                session,
                NodeCreate(id=uuid.uuid4(), type="idea", body=item["body"], origin_device="eval"),
            )
            added += 1
        await queue.sweep_unprocessed(session)
    return added


async def forget_forms() -> None:
    async with get_sessionmaker()() as session, session.begin():
        for node in await session.scalars(select(Node).where(Node.type == "idea")):
            node.metadata_ = {k: v for k, v in node.metadata_.items() if k != research_forms.KEY}
        await session.execute(delete(Chunk).where(Chunk.kind == "research_form"))
        await session.execute(delete(RadarQuery))
        await session.execute(delete(Job).where(Job.kind == "research_form"))
        await research_forms.sweep(session)


async def arxiv_titles(query: str, count: int = 3) -> list[str] | None:
    """arXiv's top titles for the query, or None if arXiv didn't answer (twice)."""
    params = {
        "search_query": " OR ".join(f"all:{word}" for word in query.split()),
        "sortBy": "relevance",
        "max_results": count,
    }
    url = f"https://export.arxiv.org/api/query?{urlencode(params)}"
    for attempt in (1, 2):
        try:
            fetched = await arxiv_fetch(url, max_bytes=1_000_000, seconds=60)
            break
        except FetchError:
            if attempt == 2:
                return None
    entries = ET.fromstring(fetched.body).findall(f"{ATOM}entry")
    return [" ".join((e.findtext(f"{ATOM}title") or "").split()) for e in entries]


def hits(form: dict[str, Any], expect: list[str]) -> list[str]:
    said = " | ".join(
        [form["core_question"], *form["terms"], *form["subfields"], *form["queries"]]
    ).lower()
    return [term for term in expect if term.lower() in said]


async def report(spec: dict[str, Any], model: str | None) -> str:
    async with get_sessionmaker()() as session:
        ideas = {n.body: n for n in await session.scalars(select(Node).where(Node.type == "idea"))}
        jobs = list(
            await session.scalars(
                select(Job).where(Job.kind == "research_form", Job.status == "done")
            )
        )
    times = [
        (j.finished_at - j.started_at).total_seconds()
        for j in jobs
        if j.finished_at and j.started_at and j.prompt_name
    ]
    body: list[str] = []
    expected = found = queries = with_papers = written = unanswered = 0
    for item in spec["ideas"]:
        node = ideas.get(item["body"])
        form = node.metadata_.get(research_forms.KEY) if node else None
        title = item["body"].split("\n")[0]
        body += [f"### {title}", ""]
        expected += len(item["expect"])
        if not form:
            body += ["No form was written.", ""]
            continue
        written += 1
        got = hits(form, item["expect"])
        found += len(got)
        body += [
            f"- **Core question:** {form['core_question']}",
            f"- **Terms:** {', '.join(form['terms'])}",
            f"- **Subfields:** {', '.join(form['subfields'])}",
            f"- **Expected terms used:** {len(got)} of {len(item['expect'])}"
            + (
                f" (missing: {', '.join(t for t in item['expect'] if t not in got)})"
                if len(got) < len(item["expect"])
                else ""
            ),
            "- **Queries and arXiv's top 3:**",
        ]
        for query in form["queries"]:
            queries += 1
            titles = await arxiv_titles(query)
            with_papers += bool(titles)
            unanswered += titles is None
            body.append(f"  - `{query}`")
            if titles is None:
                body.append("    - (arXiv didn't answer)")
            else:
                body += [f"    - {t}" for t in titles] or ["    - (nothing found)"]
        body.append("")

    head = [
        "# Research form eval (P2-12)",
        "",
        f"Run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC with `{model}` on a throwaway database, by"
        " `backend/scripts/research_form_eval.py` over `tests/evals/corpus/research_form.json`"
        f" ({len(spec['ideas'])} casual ideas).",
        "",
        "## Summary",
        "",
        f"- **Forms written:** {written} of {len(spec['ideas'])}, all valid (Pydantic).",
        f"- **Expected terms used:** {found} of {expected}.",
        f"- **Queries that found papers on arXiv:** {with_papers} of {queries}"
        " (top 3 by relevance; judge the titles below by eye)"
        + (f"; arXiv didn't answer {unanswered}." if unanswered else "."),
        f"- **Time per form:** median {statistics.median(times):.0f} s, max {max(times):.0f} s."
        if times
        else "- **Time:** no forms written in this run.",
        "",
        "## Each idea",
        "",
    ]
    return "\n".join(head + body) + "\n"


async def main(args: argparse.Namespace) -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing to run against {database!r}: use a throwaway *_e2e database.")
        return 2
    spec = json.loads(EVAL.read_text(encoding="utf-8"))
    try:
        if not args.rescore:
            added = await seed(spec["ideas"])
            print(f"Seeded {added} idea(s)")
            if args.rewrite:
                await forget_forms()
            print("Reading, chunking and writing forms…")
            await drain(*PIPELINE)
        print("Asking arXiv about each query…")
        REPORT.write_text(
            await report(spec, get_settings().llm_model), encoding="utf-8", newline="\n"
        )
        print(f"Wrote {REPORT.relative_to(REPO)}")
    finally:
        await get_engine().dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--rewrite", action="store_true", help="forget the forms and write them again"
    )
    parser.add_argument("--rescore", action="store_true", help="only rewrite the report")
    sys.exit(asyncio.run(main(parser.parse_args())))
