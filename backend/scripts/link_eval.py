"""The suggested-links eval (P2-11, D-077), against the real Ollama on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"; $env:DATA_DIR = "<a scratch folder>"
    uv run python -u scripts/link_eval.py

(DATA_DIR too: the arXiv paper's PDF is downloaded, and must not land among real files.)

1. Seeds the chat-with-notes corpus (tests/evals/corpus/chat_notes.json) and the extra ideas and
   notes in tests/evals/corpus/link_judge.json, once.
2. Runs ingestion, chunking and embedding (no summaries); embedding queues `link_suggest`
   for each node, and the real judge runs.
3. Scores every judged pair by topic group: a suggestion inside a group (or between
   neighbouring groups) is right, any other is wrong; `expected` pairs measure recall.
   Also shows what other score thresholds would have suggested, from the stored verdicts.
4. Writes docs/evals/link_judge-results.md.

`--rejudge` forgets the verdicts and suggestions first and judges again (a new prompt or
model). `--rescore` only rewrites the report. Refuses to run unless the database name
ends in `_e2e`.
"""

import argparse
import asyncio
import json
import statistics
import sys
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete, make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import Edge, Job, LinkSuggestion, Node
from app.schemas.nodes import NodeCreate
from app.services import jobs as queue
from app.services import suggestions
from app.services.nodes import create_node
from scripts.chat_eval import PIPELINE, drain, seed

REPO = Path(__file__).resolve().parents[2]
CHAT = REPO / "backend" / "tests" / "evals" / "corpus" / "chat_notes.json"
EVAL = REPO / "backend" / "tests" / "evals" / "corpus" / "link_judge.json"
REPORT = REPO / "docs" / "evals" / "link_judge-results.md"
THRESHOLDS = (0.3, 0.4, 0.5, 0.6)


async def seed_extra(corpus: list[dict[str, Any]]) -> int:
    added = 0
    async with get_sessionmaker()() as session, session.begin():
        for item in corpus:
            exists = await session.scalar(
                select(Node.id).where(Node.body == item["body"], Node.deleted_at.is_(None))
            )
            if exists:
                continue
            await create_node(
                session,
                NodeCreate(
                    id=uuid.uuid4(), type=item["type"], body=item["body"], origin_device="eval"
                ),
            )
            added += 1
        await queue.sweep_unprocessed(session)
    return added


async def forget_verdicts() -> None:
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(delete(LinkSuggestion))
        await session.execute(delete(Edge).where(Edge.status != "manual"))
        await session.execute(delete(Job).where(Job.kind == "link_suggest"))


async def keys_and_groups(spec: dict[str, Any]) -> tuple[dict[uuid.UUID, str], dict[str, str]]:
    """Each node's key (its address, or its title for thoughts) and each key's group."""
    groups = dict(spec["groups"]) | {item["key"]: item["group"] for item in spec["corpus"]}
    async with get_sessionmaker()() as session:
        nodes = (await session.scalars(select(Node).where(Node.deleted_at.is_(None)))).all()
    return {n.id: n.source_url or n.title for n in nodes}, groups


def right(a: str, b: str, spec: dict[str, Any]) -> bool:
    return a == b or sorted((a, b)) in [sorted(pair) for pair in spec["neighbours"]]


def simulate(rows: list[LinkSuggestion], threshold: float) -> set[uuid.UUID]:
    """Which verdicts would be suggestions with this minimum score (cap per node as built)."""
    by_node: dict[uuid.UUID, list[LinkSuggestion]] = defaultdict(list)
    for row in rows:
        if row.score is not None and row.score >= threshold:
            by_node[row.node_id].append(row)
    chosen: set[uuid.UUID] = set()
    for picks in by_node.values():
        picks.sort(key=lambda r: -(r.score or 0))
        chosen |= {r.id for r in picks[: suggestions.MAX_SUGGESTIONS]}
    return chosen


async def report(spec: dict[str, Any], model: str | None) -> str:
    keys, groups = await keys_and_groups(spec)
    async with get_sessionmaker()() as session:
        rows = list(
            await session.scalars(
                select(LinkSuggestion).order_by(LinkSuggestion.score.desc().nulls_last())
            )
        )
        jobs = list(
            await session.scalars(
                select(Job).where(Job.kind == "link_suggest", Job.status == "done")
            )
        )
        titles = {n.id: n.title for n in await session.scalars(select(Node))}
    times = [
        (j.finished_at - j.started_at).total_seconds()
        for j in jobs
        if j.finished_at and j.started_at and (j.output or {}).get("candidates")
    ]

    def group(node_id: uuid.UUID) -> str:
        return groups.get(keys.get(node_id, ""), "?")

    def pair_key(row: LinkSuggestion) -> frozenset[str]:
        return frozenset((keys.get(row.node_id, ""), keys.get(row.candidate_id, "")))

    expected = {frozenset(pair) for pair in spec["expected"]}
    # The thresholds as built, applied to the stored verdicts (the run may have used others).
    built = simulate(rows, suggestions.MIN_SCORE)
    suggested = [r for r in rows if r.id in built]
    good = [r for r in suggested if right(group(r.node_id), group(r.candidate_id), spec)]
    found = {pair_key(r) for r in suggested} & expected
    judge_right = sum(
        r.related == right(group(r.node_id), group(r.candidate_id), spec) for r in rows
    )

    lines = [
        "# Suggested links eval (P2-11)",
        "",
        f"Run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC with `{model}` on a throwaway database, by"
        " `backend/scripts/link_eval.py` over `tests/evals/corpus/link_judge.json` (the"
        f" chat-with-notes corpus plus {len(spec['corpus'])} made-up ideas and notes)."
        " Thresholds as built: similarity ≥"
        f" {suggestions.MIN_SIMILARITY}, score ≥ {suggestions.MIN_SCORE}, at most"
        f" {suggestions.MAX_SUGGESTIONS} suggestions per node,"
        f" idea↔source ×{suggestions.IDEA_SOURCE_WEIGHT}.",
        "",
        "## Summary",
        "",
        f"- **Suggestions:** {len(suggested)}, of which **{len(good)} right** by topic group"
        f" ({len(good) / len(suggested):.0%})."
        if suggested
        else "- **Suggestions:** none.",
        f"- **Expected pairs suggested:** {len(found)} of {len(expected)}.",
        f"- **Judge agrees with the groups** on {judge_right} of {len(rows)} judged pairs.",
        f"- **Time per judged node:** median {statistics.median(times):.0f} s,"
        f" max {max(times):.0f} s"
        f" ({len(times)} nodes with candidates)."
        if times
        else "- **Time:** no judged nodes.",
        "",
        "## Other thresholds (from the same verdicts)",
        "",
        "| Min score | Suggested | Right | Expected found |",
        "| --- | --- | --- | --- |",
    ]
    for threshold in THRESHOLDS:
        chosen = [r for r in rows if r.id in simulate(rows, threshold)]
        ok = sum(right(group(r.node_id), group(r.candidate_id), spec) for r in chosen)
        hit = len({pair_key(r) for r in chosen} & expected)
        lines.append(f"| {threshold} | {len(chosen)} | {ok} | {hit} of {len(expected)} |")
    lines += [
        "",
        "## Every judged pair",
        "",
        "Group: ✓ the same (or a neighbouring) topic group, ✗ different groups."
        " **Bold** = suggested with the thresholds as built; for `extends`, the second builds"
        " on the first.",
        "",
        "| Group | Pair | Sim. | Judge | Score | Reason |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        mark = "✓" if right(group(r.node_id), group(r.candidate_id), spec) else "✗"
        pair = f"{titles.get(r.node_id, '?')} → {titles.get(r.candidate_id, '?')}"
        if r.id in built:
            pair = f"**{pair}** ({r.edge_type})"
        verdict = f"{'related' if r.related else 'no'}, {r.strength}"
        value = "" if r.score is None else f"{r.score:.2f}"
        reason = (r.reason or "").replace("|", "/")
        lines.append(f"| {mark} | {pair} | {r.similarity:.2f} | {verdict} | {value} | {reason} |")
    return "\n".join(lines) + "\n"


async def main(args: argparse.Namespace) -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing to run against {database!r}: use a throwaway *_e2e database.")
        return 2
    spec = json.loads(EVAL.read_text(encoding="utf-8"))
    model = get_settings().llm_model
    try:
        if not args.rescore:
            chat = json.loads(CHAT.read_text(encoding="utf-8"))
            added = await seed(chat["corpus"]) + await seed_extra(spec["corpus"])
            print(f"Seeded {added} item(s); reading, chunking and embedding…")
            await drain(*PIPELINE)
            if args.rejudge:
                await forget_verdicts()
            async with get_sessionmaker()() as session, session.begin():
                swept = await queue.sweep_unlinked(session, suggestions.SUGGESTABLE_TYPES)
            print(f"Judging ({swept} node(s) swept)…")
            await drain("link_suggest", *PIPELINE)
        REPORT.write_text(await report(spec, model), encoding="utf-8", newline="\n")
        print(f"Wrote {REPORT.relative_to(REPO)}")
    finally:
        await get_engine().dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--rejudge", action="store_true", help="forget the verdicts and judge again"
    )
    parser.add_argument("--rescore", action="store_true", help="only rewrite the report")
    sys.exit(asyncio.run(main(parser.parse_args())))
