"""The goal conversation on the real model (P3-04, D-102), on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"
    uv run python -u scripts/goal_clarify_check.py

Five people with goals of different kinds answer the companion's questions from a script
(their answers depend only on what each question asks about). Each turn is a real
`goal_clarify` job. The first person hasn't given the hours a week for all goals yet; once
they have, it's saved as Settings would, so nobody after them should be asked. Writes
docs/evals/goal_clarify-results.md with every turn and the checks:
- done in at most 6 questions, with outcome, weeks and weekly hours;
- never a question about something already asked (answered or skipped) or already known;
- the week total asked at most once, and only while unknown.
Refuses to run unless the database name ends in `_e2e`.
"""

import asyncio
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete, make_url

from app.config import get_settings
from app.db import get_sessionmaker
from app.models import Area, Job, Node, Setting
from app.services import asking
from app.services.ollama import ollama_reachable
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks.goal_clarify import ASKS_FIELD

REPORT = Path(__file__).resolve().parents[2] / "docs" / "evals" / "goal_clarify-results.md"
STAMP = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)


@dataclass
class Person:
    name: str
    kind: str
    answers: dict[str, str]  # by what a question asks; missing → skipped
    log: list[dict[str, Any]] = field(default_factory=list)


PEOPLE = [
    Person(
        "Guitar",
        "a skill, plain answers",
        {
            "outcome": "I want to play three songs all the way through for my friends",
            "timeframe": "Three months sounds right",
            "why": "Music relaxes me and I miss playing",
            "weekly_hours": "6–8 h",
            "week_total": "About 12 hours a week",
        },
    ),
    Person(
        "Career change",
        "a big goal with its own date",
        {
            "outcome": "Land a junior machine learning engineer job by the end of June",
            "timeframe": "By the end of June",
            "why": "I want work that feels meaningful and pays the bills",
            "weekly_hours": "10 or more",
            "week_total": "Around 15 hours",
        },
    ),
    Person(
        "5 km run",
        "health, a short timeframe given when asked",
        {
            "outcome": "Run 5 km without stopping",
            "timeframe": "In about 8 weeks, before the charity run",
            "why": "To feel fit again",
            "weekly_hours": "3–5 h",
        },
    ),
    Person(
        "Read more",
        "vague, and skips questions",
        {"outcome": "Read more", "timeframe": "Not sure, a few months"},
    ),
    Person(
        "Novel draft",
        "everything in the first answer",
        {
            "outcome": (
                "Finish the first draft of my novel in six months, writing about five hours a "
                "week, because I've been putting it off for years"
            ),
            "timeframe": "Six months",
            "why": "I've been putting it off for years",
            "weekly_hours": "3–5 h",
        },
    ),
]


async def seed() -> None:
    async with get_sessionmaker()() as s, s.begin():
        for table in (Node, Area):
            await s.execute(delete(table))
        await s.execute(delete(Setting).where(Setting.key == "goal_week_minutes"))
        for name in ("Music", "Health", "Career", "Writing"):
            s.add(
                Area(
                    id=uuid.uuid4(),
                    name=name,
                    created_at=STAMP,
                    updated_at=STAMP,
                    origin_device="check",
                )
            )
        goal_id = uuid.uuid4()
        s.add(
            Node(
                id=goal_id,
                type="goal",
                title="Cook at home more",
                status="active",
                metadata_={
                    "outcome": "Cook at home more",
                    "weeks": 12,
                    "weekly_minutes": 180,
                    "starts_on": "2026-12-14",
                },
                created_at=STAMP,
                updated_at=STAMP,
                origin_device="check",
            )
        )
        s.add(
            Node(
                id=uuid.uuid4(),
                type="target",
                title="Cook dinner",
                status="active",
                metadata_={
                    "goal_id": str(goal_id),
                    "plan_version": 1,
                    "kind": "action",
                    "rrule": "FREQ=WEEKLY;BYDAY=TU,TH,SU",
                    "est_minutes": 150,
                },
                created_at=STAMP,
                updated_at=STAMP,
                origin_device="check",
            )
        )


async def one_turn(turns: list[dict[str, Any]]) -> tuple[Job, float]:
    async with get_sessionmaker()() as s, s.begin():
        job = await asking.start(s, "goal_clarify", {"goal_id": str(uuid.uuid4()), "turns": turns})
        job_id = job.id
    root = get_settings().ollama_root
    worker = Worker(
        get_sessionmaker(),
        lambda: ollama_reachable(root),
        {"goal_clarify": HANDLERS["goal_clarify"]},
    )
    started = time.monotonic()
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as s:
        found = await s.get(Job, job_id)
        assert found is not None
        return found, time.monotonic() - started


async def talk(person: Person) -> dict[str, Any]:
    turns: list[dict[str, Any]] = []
    known_before: dict[str, Any] = {}
    problems: list[str] = []
    final: dict[str, Any] = {}
    while True:
        job, seconds = await one_turn(turns)
        out = job.output or {}
        if job.status != "done":
            problems.append(f"job {job.status}: {job.error}")
            break
        if out.get("done"):
            final = out
            person.log.append({"done": True, "seconds": seconds, "attempts": job.attempts})
            break
        turn = out["turn"]
        asks = turn["asks"]
        if asks in {t["asks"] for t in turns}:
            problems.append(f"asked {asks} again (answered or skipped before)")
        if known_before.get(ASKS_FIELD[asks]) is not None:
            problems.append(f"asked {asks} while it already knew it")
        reply = person.answers.get(asks, "")
        person.log.append(
            {
                "question": turn["question"],
                "asks": asks,
                "replies": turn["replies"],
                "answer": reply,
                "seconds": seconds,
                "attempts": job.attempts,
            }
        )
        turns.append(turn | {"answer": reply})
        known_before = out.get("known") or {}
        if len(turns) > 6:
            problems.append("more than 6 questions")
            break
    asked = [t["asks"] for t in turns]
    known = final.get("known") or {}
    for need in ("outcome", "weeks", "weekly_minutes"):
        if not known.get(need):
            problems.append(f"finished without {need}")
    if known.get("week_minutes") is not None:
        async with get_sessionmaker()() as s, s.begin():  # as Settings would save it
            await s.merge(Setting(key="goal_week_minutes", value=known["week_minutes"]))
    return {
        "asked": asked,
        "known": known,
        "assumed": final.get("assumed", []),
        "problems": problems,
    }


async def main() -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing: {database} isn't a throwaway database (needs a name ending in _e2e).")
        return 2
    await seed()
    results = []
    week_total_asks = 0
    for n, person in enumerate(PEOPLE):
        print(f"{person.name}…", flush=True)
        result = await talk(person)
        asked_total = result["asked"].count("week_total")
        week_total_asks += asked_total
        if n > 0 and asked_total:
            result["problems"].append("asked the week total after it was known")
        results.append(result)
        print(f"  {len(result['asked'])} questions; problems: {result['problems'] or 'none'}")

    s = get_settings()
    passed = sum(1 for r in results if not r["problems"])
    lines = [
        "# The goal conversation on the real model (P3-04)",
        "",
        f"Model `{s.llm_model}`, prompt `goal_clarify` v1, "
        f"run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC "
        "by `scripts/goal_clarify_check.py` on a throwaway database. Five people answer from a "
        'script (by what each question asks; a missing answer is a skip). One goal ("Cook at home '
        'more", 3 h given, 2.5 h planned) is already running, and the hours a week for all goals '
        "start unknown: the first person is asked, and it's saved for the rest.",
        "",
        f"**{passed} of {len(results)} conversations passed** every check: done in at most 6 "
        "questions with outcome, weeks and weekly hours; never asking about something already "
        f"told; the week total asked once, while unknown (asked {week_total_asks} time(s) in all).",
        "",
    ]
    for person, result in zip(PEOPLE, results, strict=True):
        lines += [f"## {person.name}: {person.kind}", ""]
        for i, entry in enumerate(person.log, 1):
            if entry.get("done"):
                lines.append(
                    f"{i}. *(done, {entry['seconds']:.0f} s"
                    + (f", {entry['attempts']} tries" if entry["attempts"] > 1 else "")
                    + ")*"
                )
                continue
            replies = " · ".join(entry["replies"]) or "none"
            lines.append(
                f"{i}. **{entry['question']}** ({entry['asks']}; replies: {replies}; "
                f"{entry['seconds']:.0f} s"
                + (f", {entry['attempts']} tries" if entry["attempts"] > 1 else "")
                + ")  \n"
                f"   → {entry['answer'] or '*(skipped)*'}"
            )
        known = result["known"]
        lines += [
            "",
            f"- **Known:** outcome “{known.get('outcome')}”; why “{known.get('why')}”; "
            f"{known.get('weeks')} weeks; {known.get('weekly_minutes')} min a week; "
            f"week total {known.get('week_minutes')}; "
            f"area {'set' if known.get('area_id') else 'none'}.",
            f"- **Assumed:** {', '.join(result['assumed']) or 'nothing'}.",
            f"- **Problems:** {'; '.join(result['problems']) or 'none'}.",
            "",
        ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {REPORT}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
