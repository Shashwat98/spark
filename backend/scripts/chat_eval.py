"""The chat-with-notes eval (P2-10, D-076), against the real Ollama on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"; uv run python scripts/chat_eval.py

1. Seeds the corpus in tests/evals/corpus/chat_notes.json (links are read from the web, the arXiv
   paper's PDF too), once.
2. Runs ingestion, chunking and embedding until they're done (no summaries: retrieval
   doesn't need them, and they'd take an hour).
3. Asks every question through the real `chat_notes` job and scores it: right if the
   answer cites one of the expected notes, or (for questions the notes don't cover) says
   so. Retrieval is scored too: was an expected note among the passages at all?
4. Writes docs/evals/chat_notes-results.md.

Refuses to run unless the database name ends in `_e2e`: it writes notes and jobs.
"""

import argparse
import asyncio
import json
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import func, make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import Job, Node
from app.schemas.nodes import NodeCreate
from app.services import asking
from app.services import jobs as queue
from app.services.nodes import create_node
from app.services.ollama import ollama_reachable
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks.chat_notes import NOT_IN_NOTES

REPO = Path(__file__).resolve().parents[2]
EVAL = REPO / "backend" / "tests" / "evals" / "corpus" / "chat_notes.json"
REPORT = REPO / "docs" / "evals" / "chat_notes-results.md"
PIPELINE = ("ingest_node", "chunk_node", "embed_node")
DECLINING = ("don't say", "do not say", "don't state", "do not state", "does not state")


def worker(*kinds: str) -> Worker:
    root = get_settings().ollama_root
    return Worker(
        get_sessionmaker(), lambda: ollama_reachable(root), {k: HANDLERS[k] for k in kinds}
    )


async def seed(corpus: list[dict[str, Any]]) -> int:
    added = 0
    async with get_sessionmaker()() as session, session.begin():
        for item in corpus:
            url = item.get("url")
            exists = await session.scalar(
                select(Node.id).where(
                    Node.source_url == url if url else Node.body == item["body"],
                    Node.deleted_at.is_(None),
                )
            )
            if exists:
                continue
            node = await create_node(
                session,
                NodeCreate(
                    id=uuid.uuid4(),
                    type=item["type"],
                    body=item.get("body"),
                    source_url=url,
                    origin_device="eval",
                ),
            )
            if item.get("save_pdf"):
                node.metadata_ = node.metadata_ | {"save_pdf": True}
            added += 1
        await queue.sweep_unprocessed(session)
    return added


async def drain(*kinds: str) -> None:
    """Run jobs of these kinds until none are left waiting."""
    w = worker(*kinds)
    try:
        while True:
            if await w.run_once():
                continue
            async with get_sessionmaker()() as session:
                waiting = await session.scalar(
                    select(func.count())
                    .select_from(Job)
                    .where(Job.kind.in_(kinds), Job.status.in_(("queued", "running")))
                )
            if not waiting:
                return
            await asyncio.sleep(2)
    finally:
        await w.close()


async def last_answer(question: str) -> tuple[Job, float] | None:
    """The newest finished answer to this question already in the database (--rescore)."""
    async with get_sessionmaker()() as session:
        job = await session.scalar(
            select(Job)
            .where(Job.kind == "chat_notes", Job.status == "done")
            .where(Job.input["question"].astext == question)
            .order_by(Job.finished_at.desc())
            .limit(1)
        )
    if job is None or job.started_at is None or job.finished_at is None:
        return None
    return job, (job.finished_at - job.started_at).total_seconds()


async def ask(question: str) -> tuple[Job, float]:
    async with get_sessionmaker()() as session, session.begin():
        job = await asking.start(session, "chat_notes", {"question": question})
    started = time.perf_counter()
    await drain("chat_notes")
    async with get_sessionmaker()() as session:
        done = await session.get(Job, job.id)
    assert done is not None
    return done, time.perf_counter() - started


def matches(title: str, expected: list[str]) -> bool:
    return any(e.lower() in title.lower() for e in expected)


def score(case: dict[str, Any], job: Job) -> dict[str, Any]:
    out = job.output or {}
    cited = [c["title"] for c in out.get("citations", [])]
    sources = [s["title"] for s in out.get("sources", [])]
    expect = case["expect"]
    said = str(out.get("answer", "")).replace("’", "'").lower()
    first = said.split(". ")[0]
    declined = job.status == "done" and (
        said.startswith(NOT_IN_NOTES.lower().rstrip("."))
        or any(p in first for p in DECLINING)  # "The notes do not state the score…"
    )
    if expect:  # it should answer, citing an expected note
        right = not declined and any(matches(t, expect) for t in cited)
        found = any(matches(t, expect) for t in sources)
    else:  # the notes don't cover it: the answer should say so
        right = declined
        found = True
    return {
        "q": case["q"],
        "expect": expect,
        "status": job.status,
        "answer": out.get("answer", ""),
        "cited": cited,
        "right": right,
        "retrieved": found,
        "error": job.error,
    }


def report(rows: list[dict[str, Any]], times: list[float], model: str | None) -> str:
    right = sum(r["right"] for r in rows)
    retrieved = sum(r["retrieved"] for r in rows)
    lines = [
        "# Chat with notes: eval results",
        "",
        f"Run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `backend/scripts/chat_eval.py` on a "
        f"throwaway database, prompt `chat_notes` v1, model `{model}`. Set: `chat_notes.json`.",
        "",
        f"- **Cited the right note:** {right} of {len(rows)}",
        f"- **Right note among the passages:** {retrieved} of {len(rows)}",
        f"- **Time per question:** median {sorted(times)[len(times) // 2]:.0f} s, "
        f"slowest {max(times):.0f} s (CPU only)",
        "",
        "| # | Question | Expected | Cited | Right | Answer |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i, r in enumerate(rows, start=1):
        answer = " ".join(r["answer"].split()).replace("|", "\\|")
        expect = ", ".join(r["expect"]) or "(not in the notes)"
        cited = ", ".join(dict.fromkeys(r["cited"])) or "—"
        mark = (
            "yes" if r["right"] else ("no (" + r["status"] + ")" if r["status"] != "done" else "no")
        )
        lines.append(f"| {i} | {r['q']} | {expect} | {cited} | {mark} | {answer} |")
    return "\n".join(lines) + "\n"


async def main(args: argparse.Namespace) -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing to run on {database!r}: point DATABASE_URL at a throwaway *_e2e database.")
        return 2
    spec = json.loads(EVAL.read_text(encoding="utf-8"))
    try:
        if not (args.ask_only or args.rescore):
            print(f"seeded {await seed(spec['corpus'])} notes; reading, chunking, embedding…")
            await drain(*PIPELINE)
        rows, times, model = [], [], None
        for case in spec["questions"]:
            answered = await last_answer(case["q"]) if args.rescore else None
            job, seconds = answered or await ask(case["q"])
            model = job.model or model
            row = score(case, job)
            rows.append(row)
            times.append(seconds)
            print(f"{'ok ' if row['right'] else 'NO '} {seconds:5.0f} s  {case['q']}")
        REPORT.write_text(report(rows, times, model), encoding="utf-8", newline="\n")
        print(f"wrote {REPORT}")
    finally:
        await get_engine().dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ask-only", action="store_true", help="skip seeding and processing")
    parser.add_argument(
        "--rescore", action="store_true", help="score the answers already stored; ask only new ones"
    )
    sys.exit(asyncio.run(main(parser.parse_args())))
