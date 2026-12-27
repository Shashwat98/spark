"""Model evals per task (P2-24, D-090): freeze inputs, run models, score, report.

    uv run python -u scripts/eval.py run --task map_quick_log --model qwen3.5:4b
    uv run python -u scripts/eval.py run --task all --model gemma4:e4b --subset
    uv run python scripts/eval.py blind            # the owner's blind sample
    uv run python scripts/eval.py report           # docs/evals/models.md
    uv run python scripts/eval.py sets             # docs/evals/goal-sets.md, to approve

`run` asks one model every case of a task's set (tests/evals/sets/, built by
tests/evals/tasks.py) the way the worker would, and appends each result to
docs/evals/runs/<task>/<model>.jsonl; a case already there is skipped, so a run can be
stopped and resumed. `--subset` runs every third case (the challengers' tier).

`freeze links-chat` and `freeze radar` build the sets whose inputs come from retrieval
(link candidates, chat passages, chunks to summarise, radar papers). They seed the
corpora in tests/evals/corpus/ on a THROWAWAY database and need, as the other evals do:

    $env:DATABASE_URL = "...spark_e2e"; $env:DATA_DIR = "<a scratch folder>"

`blind` writes docs/evals/blind-sample.md: for the tasks with no keep/dismiss, the same
cases answered by each model, in shuffled order with the model names hidden (the key is
docs/evals/blind-key.json). The owner ticks the answers worth keeping; `report` reads the
ticks.
"""

import argparse
import asyncio
import json
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import Chunk, Node
from app.services import radar, suggestions
from app.services.ollama import ollama_reachable
from app.services.search import hybrid
from app.worker.handlers import Park, Transient
from app.worker.tasks.chat_notes import MAX_SOURCES, passages_text
from app.worker.tasks.search import embed_query
from tests.evals.harness import CORPUS_DIR, SETS_DIR, Result, run_case
from tests.evals.registry import GOAL_TASKS, TASKS

REPO = Path(__file__).resolve().parents[2]
EVALS = REPO / "docs" / "evals"
RUNS = EVALS / "runs"
REPORT = EVALS / "models.md"
GOAL_SETS = EVALS / "goal-sets.md"
BLIND = EVALS / "blind-sample.md"
BLIND_KEY = EVALS / "blind-key.json"
BLIND_CASES = 6  # per task
CHUNKS_PER_SOURCE = 4


def runs_file(task: str, model: str) -> Path:
    return RUNS / task / f"{re.sub(r'[^a-z0-9.]+', '-', model.lower())}.jsonl"


def read_runs(task: str, model: str) -> list[Result]:
    path = runs_file(task, model)
    if not path.exists():
        return []
    return [Result.from_json(json.loads(line)) for line in path.read_text("utf-8").splitlines()]


def all_runs() -> dict[str, dict[str, list[Result]]]:
    """task → model → results (the newest result per case), scored again with the task's
    current properties: a fairer check applies to stored answers without asking again."""
    out: dict[str, dict[str, list[Result]]] = defaultdict(dict)
    for path in sorted(RUNS.glob("*/*.jsonl")):
        results = [Result.from_json(json.loads(x)) for x in path.read_text("utf-8").splitlines()]
        if not results:
            continue
        task = TASKS[path.parent.name]
        cases = {str(c["id"]): c for c in task.cases()}
        latest = {r.case: r for r in results if r.case in cases}
        for r in latest.values():
            if r.valid:
                r.checks, r.scores = task.properties(cases[r.case], r.output)
        out[path.parent.name][results[0].model] = list(latest.values())
    return out


def write_set(task: str, about: str, cases: list[dict[str, Any]]) -> None:
    path = SETS_DIR / f"{task}.json"
    body = json.dumps({"about": about, "cases": cases}, ensure_ascii=False, indent=1)
    path.write_text(body + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(cases)} case(s) to {path.relative_to(REPO)}")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48]


# ---------------------------------------------------------------- run


async def run(task_names: list[str], model: str, subset: bool) -> int:
    settings = get_settings()
    if not await ollama_reachable(settings.ollama_root):
        print(f"Ollama isn't answering at {settings.ollama_root}.")
        return 2
    for name in task_names:
        task = TASKS[name]
        cases = task.cases()
        if subset:
            cases = cases[::3]
        done = {r.case for r in read_runs(name, model)}
        todo = [c for c in cases if str(c["id"]) not in done]
        print(f"{name} on {model}: {len(todo)} to run ({len(cases) - len(todo)} done)")
        path = runs_file(name, model)
        path.parent.mkdir(parents=True, exist_ok=True)
        for case in todo:
            try:
                result = await run_case(task, case, model)
            except (Transient, Park) as exc:
                print(f"  stopped: {exc}")
                return 1
            with path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(result.as_json(), ensure_ascii=False) + "\n")
            mark = "keep" if result.keep else ("valid" if result.valid else "INVALID")
            failed = [k for k, v in result.checks.items() if not v]
            print(f"  {case['id']}: {mark} {result.seconds:.0f}s {' '.join(failed)}", flush=True)
    return 0


# ---------------------------------------------------------------- freeze


def refuse_unless_throwaway() -> bool:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing to run against {database!r}: use a throwaway *_e2e database.")
        return True
    if get_settings().data_dir is None:
        print("Set DATA_DIR to a scratch folder: the arXiv paper's PDF is downloaded.")
        return True
    return False


async def freeze_links_chat() -> None:
    from scripts.chat_eval import PIPELINE, drain, seed
    from scripts.link_eval import keys_and_groups, right, seed_extra

    chat = json.loads((CORPUS_DIR / "chat_notes.json").read_text(encoding="utf-8"))
    spec = json.loads((CORPUS_DIR / "link_judge.json").read_text(encoding="utf-8"))
    added = await seed(chat["corpus"]) + await seed_extra(spec["corpus"])
    print(f"Seeded {added} item(s); reading, chunking and embedding…")
    await drain(*PIPELINE)
    embedder = get_settings().embed_model
    keys, groups = await keys_and_groups(spec)

    link_cases = []
    async with get_sessionmaker()() as session:
        nodes = list(
            await session.scalars(
                select(Node).where(Node.deleted_at.is_(None)).order_by(Node.created_at)
            )
        )
        for node in nodes:
            if not suggestions.suggestable(node) or keys.get(node.id) not in groups:
                continue
            found = await suggestions.candidates(session, node, embedder or "")
            if not found:
                continue
            group = groups[keys[node.id]]
            link_cases.append(
                {
                    "id": slug(node.title),
                    "subject": {
                        "type": node.type,
                        "title": node.title,
                        "text": await suggestions.subject_text(session, node),
                        "group": group,
                    },
                    "candidates": [
                        {
                            "type": c.type,
                            "title": c.title,
                            "snippet": c.snippet,
                            "similarity": round(c.similarity, 4),
                            "group": groups.get(keys.get(c.node_id, ""), "?"),
                            "related": right(group, groups.get(keys.get(c.node_id, ""), "?"), spec),
                        }
                        for c in found
                    ],
                }
            )

        chat_cases = []
        for n, q in enumerate(chat["questions"], 1):
            vector, model = await embed_query(q["q"])
            hits = await hybrid(session, q["q"], vector, model, limit=MAX_SOURCES, per_node=2)
            if not hits:
                continue  # the handler answers without the model
            chat_cases.append(
                {
                    "id": f"q{n:02d}",
                    "q": q["q"],
                    "expect": q["expect"],
                    "titles": [h.title for h in hits],
                    "passages": passages_text(hits, q["q"]),
                }
            )

        chunk_cases = []
        sources = [n for n in nodes if n.type == "source"]
        for node in sources:
            chunks = list(
                await session.scalars(
                    select(Chunk)
                    .where(Chunk.node_id == node.id, Chunk.kind == "content")
                    .order_by(Chunk.seq)
                )
            )
            for chunk in suggestions.spread(chunks, CHUNKS_PER_SOURCE):
                section = " › ".join((chunk.locator or {}).get("heading_path", [])) or "—"
                chunk_cases.append(
                    {
                        "id": f"{slug(node.title)[:24]}-{chunk.seq}",
                        "title": node.title,
                        "section": section,
                        "text": chunk.text,
                    }
                )

    write_set(
        "link_judge",
        "Link judge eval (P2-24), frozen by `scripts/eval.py freeze links-chat` from the "
        "corpora in tests/evals/corpus/ (chat_notes.json + link_judge.json): each node's "
        "real candidates and subject text, as `link_suggest` builds them, with `related` "
        "from the topic groups (same group or neighbouring groups).",
        link_cases,
    )
    write_set(
        "chat_notes",
        "Chat with notes eval (P2-24), frozen by `scripts/eval.py freeze links-chat`: the "
        "questions in tests/evals/corpus/chat_notes.json with the passages hybrid retrieval "
        "found for each, as `chat_notes` builds them.",
        chat_cases,
    )
    write_set(
        "chunk_summary",
        f"Chunk summary eval (P2-24), frozen by `scripts/eval.py freeze links-chat`: up to "
        f"{CHUNKS_PER_SOURCE} chunks spread through each source of the chat corpus.",
        chunk_cases,
    )


async def freeze_radar() -> None:
    from scripts.chat_eval import drain, worker
    from scripts.research_form_eval import PIPELINE, seed

    spec = json.loads((CORPUS_DIR / "research_form.json").read_text(encoding="utf-8"))
    print(f"Seeded {await seed(spec['ideas'])} idea(s); writing research forms…")
    await drain(*PIPELINE)
    w = worker("radar_fetch")
    print(f"Nightly run queued: {await w.radar_if_due()}. Searching arXiv and Semantic Scholar…")
    await w.close()
    await drain("radar_fetch")
    print("Embedding abstracts…")
    await drain("embed_node")

    old: dict[tuple[str, str], bool | None] = {}
    path = SETS_DIR / "radar_judge.json"
    if path.exists():  # keep labels already given
        for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
            for p in case["papers"]:
                old[(case["title"], p["title"])] = p.get("related")

    embedder = get_settings().embed_model or ""
    cases = []
    async with get_sessionmaker()() as session:
        ideas = list(
            await session.scalars(
                select(Node)
                .where(Node.type == "idea", Node.deleted_at.is_(None))
                .order_by(Node.created_at)
            )
        )
        for idea in ideas:
            form = idea.metadata_.get("research_form")
            if not form:
                continue
            found = await radar.candidates(session, idea, embedder)
            if not found:
                continue
            cases.append(
                {
                    "id": slug(idea.title),
                    "title": idea.title,
                    "idea": (idea.body or idea.title).strip()[:1500],
                    "form": {k: form.get(k) for k in ("core_question", "terms", "subfields")},
                    "papers": [
                        {
                            "title": c.title,
                            "year": c.year,
                            "abstract": c.abstract,
                            "similarity": round(c.similarity, 4),
                            "related": old.get((idea.title, c.title)),
                        }
                        for c in found
                    ],
                }
            )
    write_set(
        "radar_judge",
        "Radar judge eval (P2-24), frozen by `scripts/eval.py freeze radar`: the ideas in "
        "tests/evals/corpus/research_form.json, their research forms, and the real arXiv "
        "papers the radar found closest to each (as `radar_match` gets them). `related` was "
        "labelled by hand (Claude, for the owner to check): does the paper bear on the idea?",
        cases,
    )


# ---------------------------------------------------------------- blind sample and report


def blind() -> None:
    runs = all_runs()
    rng = random.Random(24)
    key: dict[str, dict[str, str]] = {}
    lines = [
        "# Blind sample (P2-24)",
        "",
        "The same inputs, answered by each model, in shuffled order; which model wrote which is "
        "in `blind-key.json` (don't peek). Tick `[x]` every answer you'd be glad to see in "
        "Spark, leave the rest. Answers that failed validation aren't shown (Spark would "
        "never show them either). Then ask Claude to run `scripts/eval.py report`.",
        "",
    ]
    for name, task in TASKS.items():
        if not task.blind or name not in runs:
            continue
        models = sorted(runs[name])
        by_case = {m: {r.case: r for r in runs[name][m]} for m in models}
        shared = [c for c in by_case[models[0]] if all(c in by_case[m] for m in models)]
        cases = {str(c["id"]): c for c in task.cases()}
        picked = rng.sample(shared, min(BLIND_CASES, len(shared)))
        lines += [f"## {name}", ""]
        for case_id in sorted(picked):
            lines += [f"### {case_id}", "", *quote(task.variables(cases[case_id])), ""]
            order = models[:]
            rng.shuffle(order)
            for letter, model in zip("ABC", order, strict=False):
                result = by_case[model][case_id]
                key[f"{name}/{case_id}/{letter}"] = {"model": model}
                if result.valid:
                    lines.append(f"- [ ] **{letter}:** {task.show(result.output)}")
                else:
                    lines.append(f"- **{letter}:** (didn't validate)")
            lines.append("")
    BLIND.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    BLIND_KEY.write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {BLIND.relative_to(REPO)} and {BLIND_KEY.relative_to(REPO)}")


def quote(variables: dict[str, str]) -> list[str]:
    out = []
    for name, value in variables.items():
        text = " ".join(value.split())
        out.append(f"> **{name}:** {text[:600]}{'…' if len(text) > 600 else ''}  ")
    return out


def blind_scores() -> dict[tuple[str, str], tuple[int, int]]:
    """(task, model) → (ticked, shown), from the owner's ticks."""
    if not BLIND.exists() or not BLIND_KEY.exists():
        return {}
    key = json.loads(BLIND_KEY.read_text(encoding="utf-8"))
    out: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    task = case = ""
    for line in BLIND.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            task = line[3:].strip()
        elif line.startswith("### "):
            case = line[4:].strip()
        elif m := re.match(r"- \[( |x|X)\] \*\*([ABC]):\*\*", line):
            model = key[f"{task}/{case}/{m.group(2)}"]["model"]
            tally = out[(task, model)]
            tally[0] += m.group(1) != " "
            tally[1] += 1
    if not any(t[0] for t in out.values()):
        return {}  # not scored yet
    return {k: (v[0], v[1]) for k, v in out.items()}


def sets() -> None:
    """The goal tasks' cases as the owner reads them before any model runs (P3-15)."""
    lines = [
        "# The goal tasks' eval sets (P3-15)",
        "",
        "Written by `backend/scripts/eval.py sets` from `backend/tests/evals/sets/`. Each case is "
        "one situation Spark's model has to handle, and what a good answer does in it. Each task "
        "starts with the rules every one of its answers is held to: *valid* is Spark's own check, "
        "*keep* is what this eval adds. Nothing here is from your own data.",
        "",
    ]
    for name, task in GOAL_TASKS.items():
        cases = task.cases()
        lines += [f"## {name} ({len(cases)} cases)", "", task.about, ""]
        for case in cases:
            lines.append(f"**{case['id']} · {case['tests']}**")
            lines += [f"- {line}" for line in task.outline(case)]
            lines.append("")
    GOAL_SETS.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {GOAL_SETS.relative_to(REPO)}")


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "—"


def summary_row(results: list[Result]) -> dict[str, Any]:
    secs = sorted(r.seconds for r in results)
    scores: dict[str, list[float]] = defaultdict(list)
    for r in results:
        for k, v in r.scores.items():
            scores[k].append(v)
    checks: dict[str, list[bool]] = defaultdict(list)
    for r in results:
        for k, v in r.checks.items():
            checks[k].append(v)
    return {
        "n": len(results),
        "valid": sum(r.valid for r in results),
        "first": sum(r.valid and not r.retried for r in results),
        "keep": sum(r.keep for r in results),
        "median": statistics.median(secs) if secs else 0.0,
        "p90": secs[min(len(secs) - 1, int(0.9 * len(secs)))] if secs else 0.0,
        "scores": {k: statistics.mean(v) for k, v in scores.items()},
        "checks": {k: (sum(v), len(v)) for k, v in checks.items()},
    }


def report() -> None:
    runs = all_runs()
    human = blind_scores()
    lines = [
        "# Model evals per task (P2-24)",
        "",
        f"Written {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `backend/scripts/eval.py report` "
        "from `docs/evals/runs/`. Each case is asked the way the worker asks: the task's "
        "prompt, schema, temperature and token budget, one retry with the error. Valid = "
        "passed the production validators (after the retry); keep = valid and every "
        "property true (tests/evals/tasks.py and goal_tasks.py say what each task checks). In "
        "P2-24 the challengers ran every third case unless noted, so compare them with qwen on "
        "the same cases (the 'same cases' rows); the goal tasks (P3-15) ran every case on both "
        "models.",
        "",
    ]
    for name, task in TASKS.items():
        if name not in runs:
            continue
        lines += [f"## {name}", "", task.about, ""]
        models = sorted(runs[name], key=lambda m: -len(runs[name][m]))
        lines += [
            "| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        smallest = min(len(runs[name][m]) for m in models)
        common = set.intersection(*({r.case for r in runs[name][m]} for m in models))
        for model in models:
            rows = [("", runs[name][model])]
            if len(runs[name][model]) > smallest:
                rows.append((" (same cases)", [r for r in runs[name][model] if r.case in common]))
            for suffix, results in rows:
                s = summary_row(results)
                scores = ", ".join(f"{k} {v:.2f}" for k, v in s["scores"].items()) or "—"
                lines.append(
                    f"| `{model}`{suffix} | {s['n']} | {pct(s['valid'], s['n'])} | "
                    f"{pct(s['first'], s['n'])} | {pct(s['keep'], s['n'])} | {scores} | "
                    f"{s['median']:.0f} | {s['p90']:.0f} |"
                )
        lines.append("")
        lines += ["Properties (valid answers):", ""]
        for model in models:
            s = summary_row(runs[name][model])
            checks = ", ".join(f"{k} {a}/{b}" for k, (a, b) in s["checks"].items())
            lines.append(f"- `{model}`: {checks or '—'}")
        if task.blind and any(k[0] == name for k in human):
            lines.append("")
            lines.append(
                "Your blind ticks: "
                + ", ".join(f"`{m}` {pct(*human[(name, m)])}" for m in models if (name, m) in human)
            )
        lines.append("")
        lines += ["<details><summary>Every answer</summary>", ""]
        cases = {str(c["id"]): c for c in task.cases()}
        by_model = {m: {r.case: r for r in runs[name][m]} for m in models}
        for case_id in sorted({r.case for m in models for r in runs[name][m]}):
            if case_id not in cases:
                continue
            lines.append(f"**{case_id}**")
            lines.append("")
            for model in models:
                r = by_model[model].get(case_id)
                if r is None:
                    continue
                failed = [k for k, v in r.checks.items() if not v]
                verdict = (
                    "keep"
                    if r.keep
                    else (f"valid, not {', '.join(failed)}" if r.valid else f"invalid: {r.error}")
                )
                shown = task.show(r.output) if r.valid else ""
                lines.append(f"- `{model}` ({r.seconds:.0f} s, {verdict}): {shown}")
            lines.append("")
        lines += ["</details>", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {REPORT.relative_to(REPO)}")


async def main(args: argparse.Namespace) -> int:
    try:
        if args.command == "run":
            names = list(TASKS) if args.task == "all" else args.task.split(",")
            return await run(names, args.model, args.subset)
        if args.command == "freeze":
            if refuse_unless_throwaway():
                return 2
            started = time.monotonic()
            await (freeze_links_chat() if args.what == "links-chat" else freeze_radar())
            print(f"Done in {(time.monotonic() - started) / 60:.0f} min")
        elif args.command == "blind":
            blind()
        elif args.command == "report":
            report()
        elif args.command == "sets":
            sets()
        return 0
    finally:
        await get_engine().dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    r = commands.add_parser("run", help="ask one model a task's cases")
    r.add_argument("--task", required=True, help="a task, several with commas, or 'all'")
    r.add_argument("--model", required=True)
    r.add_argument("--subset", action="store_true", help="every third case")
    f = commands.add_parser("freeze", help="build a retrieval-dependent set (_e2e only)")
    f.add_argument("what", choices=["links-chat", "radar"])
    commands.add_parser("blind", help="write the owner's blind sample")
    commands.add_parser("report", help="write docs/evals/models.md")
    commands.add_parser("sets", help="write docs/evals/goal-sets.md, for the owner to approve")
    sys.exit(asyncio.run(main(parser.parse_args())))
