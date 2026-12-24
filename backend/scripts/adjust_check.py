"""Weekly adjust on the real model (P3-09, D-107), on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"
    uv run python -u scripts/adjust_check.py

Three goals started two weeks before the reviewed week (so it's week 2), with that week's
tasks done or not, and a few open tasks of the person's own:
- Guitar, a good week: every practice done, the restringing done, picking songs not started;
- 5 km run, a quiet week: nothing done (the note must still lead warmly, no guilt);
- Novel, partly: one writing session of three, and a stretching minutes target.
Each gets an `adjust_note` job. Then `lighten_week` for Guitar (45 of 90 min free), the run
(60 of 260 min, a metric target included) and the novel (100 of 180 min). Writes
docs/evals/adjust-results.md with every note and lighter week, and the checks:
- valid on the first or second try (the handler already refuses guilt words, invented task
  labels and lighter weeks that don't fit, so a pass means the second try at most);
- at most three one-offs proposed; a reused task is one of the person's own;
- the lighter week fits the hours free and is lighter than now (counted in code).
Refuses to run unless the database name ends in `_e2e`.
"""

import asyncio
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete, make_url, select

from app.config import get_settings
from app.db import get_sessionmaker
from app.models import Area, Edge, Event, Job, Metric, Node, Task, Tracker
from app.services import asking
from app.services import goals as plans
from app.services.ollama import ollama_reachable
from app.stats import goals as stats
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker

REPORT = Path(__file__).resolve().parents[2] / "docs" / "evals" / "adjust-results.md"
TODAY = datetime.now().date()
WEEK = stats.week_start_of(TODAY) - timedelta(days=7)  # last week, all of it counted
STARTED = WEEK - timedelta(days=7)
STAMP = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
DEVICE = "check"
OWN_TASKS = ["Book a guitar lesson", "Buy running shoes", "Return library books", "Call mum"]

# goal: outcome, why, minutes a week, targets, free minutes for the lighter week
# target: title, kind, rrule or due offset (days from WEEK), est minutes a week, done
GOALS: dict[str, dict[str, Any]] = {
    "Guitar": {
        "outcome": "Play three songs start to finish",
        "why": "To play for friends",
        "minutes": 120,
        "free": 45,
        "targets": [
            ("Practice chord changes", "action", "FREQ=WEEKLY;BYDAY=MO,WE,FR", 90, 3),
            ("Restring the guitar", "once", 0, 20, 1),
            ("Pick the three songs", "once", 2, 30, 0),
        ],
    },
    "5 km run": {
        "outcome": "Run 5 km without stopping",
        "why": "To feel fit again",
        "minutes": 300,
        "free": 60,
        "targets": [
            ("Easy run", "action", "FREQ=WEEKLY;BYDAY=TU,TH,SA", 120, 0),
            ("Plan a route near home", "once", 1, 20, 0),
            ("Stretch", "metric", None, 140, 0),
        ],
    },
    "Novel": {
        "outcome": "Finish the first draft of my novel",
        "why": "I've been putting it off for years",
        "minutes": 240,
        "free": 100,
        "targets": [
            ("Write a scene", "action", "FREQ=WEEKLY;BYDAY=TU,TH,SA", 180, 1),
            ("Outline the middle chapters", "once", 3, 45, 0),
        ],
    },
}


def stamps() -> dict[str, Any]:
    return {"created_at": STAMP, "updated_at": STAMP, "origin_device": DEVICE}


async def seed() -> dict[str, uuid.UUID]:
    """A clean slate: an area, a stretching metric, the person's own tasks and the goals."""
    ids: dict[str, uuid.UUID] = {}
    async with get_sessionmaker()() as s, s.begin():
        for model in (Event, Edge, Task, Node, Metric, Tracker, Area):
            await s.execute(delete(model))
        area = uuid.uuid4()
        s.add(Area(id=area, name="Me", **stamps()))
        await s.flush()
        tracker = uuid.uuid4()
        s.add(Tracker(id=tracker, area_id=area, name="Body", **stamps()))
        await s.flush()
        stretch = uuid.uuid4()
        s.add(
            Metric(
                id=stretch, tracker_id=tracker, name="Stretching", type="duration",
                target={"value": 1200, "per": "day", "direction": "at_least"}, **stamps(),
            )
        )  # fmt: skip
        for title in OWN_TASKS:
            s.add(Task(id=uuid.uuid4(), title=title, status="open", **stamps()))
        for name, g in GOALS.items():
            goal_id = ids[name] = uuid.uuid4()
            s.add(
                Node(
                    id=goal_id, type="goal", title=g["outcome"], status="active", area_id=area,
                    metadata_={"outcome": g["outcome"], "why": g["why"], "weeks": 13,
                               "weekly_minutes": g["minutes"], "plan_version": 1,
                               "starts_on": STARTED.isoformat()},
                    **stamps(),
                )
            )  # fmt: skip
            await s.flush()
            for title, kind, when, minutes, done in g["targets"]:
                target_id = uuid.uuid4()
                meta: dict[str, Any] = {
                    "goal_id": str(goal_id),
                    "plan_version": 1,
                    "kind": kind,
                    "est_minutes": minutes,
                }
                if kind == "action":
                    meta["rrule"] = when
                if kind == "metric":
                    meta |= {
                        "metric_id": str(stretch),
                        "target": {"value": 1200, "per": "day", "direction": "at_least"},
                    }
                else:
                    task_id = plans.task_id_for(str(target_id))
                    meta["task_id"] = task_id
                    days = when.rpartition("BYDAY=")[2].split(",") if kind == "action" else []
                    s.add(
                        Task(
                            id=uuid.UUID(task_id), title=title, goal_id=goal_id, area_id=area,
                            rrule=when if kind == "action" else None,
                            starts_on=STARTED if kind == "action" else None,
                            due_date=WEEK + timedelta(days=when) if kind == "once" else None,
                            est_minutes=minutes // len(days) if days else minutes,
                            status="done" if kind == "once" and done else "open", **stamps(),
                        )
                    )  # fmt: skip
                    if kind == "action":
                        week_days = [
                            WEEK + timedelta(days=n)
                            for n in range(7)
                            if (WEEK + timedelta(days=n)).strftime("%a")[:2].upper() in days
                        ]
                        await s.flush()
                        for day in week_days[:done]:
                            s.add(
                                Event(
                                    id=uuid.uuid4(), kind="task_done", task_id=uuid.UUID(task_id),
                                    ts=datetime(day.year, day.month, day.day, 18, tzinfo=UTC),
                                    payload={"occurrence_date": day.isoformat()}, **stamps(),
                                )
                            )  # fmt: skip
                s.add(Node(id=target_id, type="target", title=title, status="active",
                           metadata_=meta, **stamps()))  # fmt: skip
    return ids


async def run_job(kind: str, payload: dict[str, Any]) -> tuple[Job, float]:
    async with get_sessionmaker()() as s, s.begin():
        job_id = (await asking.start(s, kind, payload)).id
    root = get_settings().ollama_root
    worker = Worker(get_sessionmaker(), lambda: ollama_reachable(root), {kind: HANDLERS[kind]})
    started = time.monotonic()
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as s:
        found = await s.get(Job, job_id)
        assert found is not None
        return found, time.monotonic() - started


def tries(job: Job) -> str:
    return f"{job.attempts} {'try' if job.attempts == 1 else 'tries'}"


async def main() -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing: {database} isn't a throwaway database (needs a name ending in _e2e).")
        return 2
    ids = await seed()
    async with get_sessionmaker()() as s:
        own = {
            str(t.id): t.title for t in await s.scalars(select(Task).where(Task.goal_id.is_(None)))
        }
    sections: list[str] = []
    passed = runs = 0
    for name, g in GOALS.items():
        print(f"{name}: note…", flush=True)
        job, seconds = await run_job(
            "adjust_note", {"goal_id": str(ids[name]), "week_start": WEEK.isoformat()}
        )
        out = job.output or {}
        problems = [] if job.status == "done" else [f"job {job.status}: {job.error}"]
        if job.attempts > 2:
            problems.append(tries(job))
        proposed = out.get("next_week", [])
        if len(proposed) > 3:
            problems.append(f"{len(proposed)} one-offs")
        problems += [
            f"reused a task that isn't the person's own: {p['title']!r}"
            for p in proposed
            if p.get("task_id") and p["task_id"] not in own
        ]
        runs += 1
        passed += not problems
        print(f"  {out.get('note')!r}; problems: {problems or 'none'}")
        sections += [
            f"## {name}: “{g['outcome']}”",
            "",
            "The week: "
            + "; ".join(
                f"{t[0]} ({t[1]}, {t[4]} done)" if t[1] != "metric" else f"{t[0]} (minutes target)"
                for t in g["targets"]
            )
            + f". SQL: {stats.round_half_up(out.get('planned_minutes', 0) / 6) / 10:g} h planned, "
            f"{stats.round_half_up(out.get('done_minutes', 0) / 6) / 10:g} h done, "
            f"{out.get('things_done')} of {out.get('things')} things.",
            "",
            f"**Note** ({seconds:.0f} s, {tries(job)}): {out.get('note', '—')}",
            "",
            "**Next week, proposed:**",
            *(
                [
                    f"- {p['title']}: {p['minutes']} min"
                    + (" *(the person's own task)*" if p.get("task_id") else "")
                    for p in proposed
                ]
                or ["- *(none)*"]
            ),
            "",
        ]
        print(f"{name}: lighter week, {g['free']} min free…", flush=True)
        light, light_seconds = await run_job(
            "lighten_week", {"goal_id": str(ids[name]), "free_minutes": g["free"]}
        )
        lo = light.output or {}
        lproblems = [] if light.status == "done" else [f"job {light.status}: {light.error}"]
        if light.attempts > 2:
            lproblems.append(tries(light))
        if light.status == "done" and not (
            lo["lighter_minutes"] <= g["free"] and lo["lighter_minutes"] < lo["planned_minutes"]
        ):
            lproblems.append("not lighter, or still over the hours free")
        runs += 1
        passed += not lproblems
        print(f"  {lo.get('summary')!r}; problems: {lproblems or 'none'}")
        sections += [
            f"**Lighter week** with {g['free']} min free ({light_seconds:.0f} s, {tries(light)}): "
            f"{lo.get('summary', '—')} {lo.get('planned_minutes')} → **{lo.get('lighter_minutes')}"
            " min** a week.",
            "",
            *[
                f"- {t['title']}: "
                + ", ".join(
                    f"{k} {v}"
                    for k, v in t["metadata"].items()
                    if k not in ("full",) and v is not None
                )
                + f" (full: {t['metadata']['full']})"
                for t in lo.get("targets", [])
            ],
            "",
            f"- **Problems:** {'; '.join(problems + lproblems) or 'none'}.",
            "",
        ]

    settings = get_settings()
    lines = [
        "# Weekly adjust on the real model (P3-09)",
        "",
        f"Model `{settings.llm_model}`, prompts `adjust_note` v1 and `lighten_week` v1, run "
        f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `scripts/adjust_check.py` on a throwaway "
        f"database. The reviewed week is {WEEK:%d %b} to {WEEK + timedelta(days=6):%d %b %Y}, "
        "week 2 of each goal. The person's own open tasks: "
        + ", ".join(f"“{t}”" for t in OWN_TASKS)
        + ".",
        "",
        f"**{passed} of {runs} jobs passed** every check: valid on the first or second try "
        "(no guilt words, nothing invented), at most three one-offs, a reused task the "
        "person's own; the lighter week within the hours free and lighter than now.",
        "",
        *sections,
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {REPORT}")
    return 0 if passed == runs else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
