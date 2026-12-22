"""Plan proposals on the real model (P3-05, D-103), on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"
    uv run python -u scripts/plan_goal_check.py

The five goals from the conversation check (P3-04), as the conversation left them, plus the
same career goal with a seeded tight week (45 min). The person has a few trackers and open
tasks the plans may use. Each plan is a real `plan_goal` job. Then the tight plan is edited
by hand until it's over budget (D-095's second path) and Trim it is pressed. Writes
docs/evals/plan_goal-results.md with every plan and the checks:
- valid on the first or second try;
- every task and metric in a plan exists (nothing invented survives);
- its hours a week counted in code, and within the goal's hours (+10%) or marked over budget;
- Trim it makes the edited plan lighter;
- Change (P3-06, D-104) on the guitar plan takes Fridays and weekends out.
Refuses to run unless the database name ends in `_e2e`.
"""

import asyncio
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete, make_url, select

from app.config import get_settings
from app.db import get_sessionmaker
from app.models import Area, Edge, Job, Metric, Node, Task, Tracker
from app.services import asking
from app.services import goal_proposals as proposals
from app.services.ollama import ollama_reachable
from app.stats.goals import plan_minutes
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker

REPORT = Path(__file__).resolve().parents[2] / "docs" / "evals" / "plan_goal-results.md"
STAMP = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)
DEVICE = "check"

# name, area, outcome, why, weeks, minutes a week (as P3-04's check left them)
GOALS = [
    ("Guitar", "Music", "Play three songs all the way through for my friends",
     "Music relaxes me and I miss playing", 13, 420),
    ("Career change", "Career", "Land a junior machine learning engineer job",
     "Work that feels meaningful and pays the bills", 26, 600),
    ("5 km run", "Health", "Run 5 km without stopping", "To feel fit again", 8, 240),
    ("Read more", None, "Read more", None, 13, 240),
    ("Novel draft", "Writing", "Finish the first draft of my novel",
     "I've been putting it off for years", 26, 300),
    ("Tight week", "Career", "Land a junior machine learning engineer job",
     "Work that feels meaningful and pays the bills", 26, 45),
]  # fmt: skip
CHANGE = "No practice on Fridays or weekends, I work late and visit family"
TASKS = [
    "Buy running shoes",
    "Draft cover letter for ML role",
    "Return library books",
    "Call mum about Sunday",
    "Restring the guitar",
    "Book dentist appointment",
]
TRACKERS = [  # tracker, area, metric, type, unit
    ("Running", "Health", "Distance", "number", "km"),
    ("Reading", None, "Pages", "number", "pages"),
    ("Sleep", "Health", "Sleep", "duration", None),
    ("Writing", "Writing", "Words", "number", "words"),
]


def stamps() -> dict[str, Any]:
    return {"created_at": STAMP, "updated_at": STAMP, "origin_device": DEVICE}


async def seed() -> dict[str, uuid.UUID]:
    """A clean slate: areas, trackers, open tasks, one running goal, and the goals to plan."""
    goal_ids: dict[str, uuid.UUID] = {}
    async with get_sessionmaker()() as s, s.begin():
        await s.execute(delete(Edge))
        await s.execute(delete(Task))
        await s.execute(delete(Node))
        await s.execute(delete(Metric))
        await s.execute(delete(Tracker))
        await s.execute(delete(Area))
        areas = {}
        for name in ("Music", "Health", "Career", "Writing", "Home"):
            areas[name] = uuid.uuid4()
            s.add(Area(id=areas[name], name=name, **stamps()))
        await s.flush()
        for tracker_name, area, metric, kind, unit in TRACKERS:
            tracker_id = uuid.uuid4()
            s.add(
                Tracker(id=tracker_id, area_id=areas[area or "Home"], name=tracker_name, **stamps())
            )
            await s.flush()
            s.add(
                Metric(
                    id=uuid.uuid4(), tracker_id=tracker_id, name=metric, type=kind, unit=unit,
                    **stamps(),
                )
            )  # fmt: skip
        for title in TASKS:
            s.add(Task(id=uuid.uuid4(), title=title, status="open", **stamps()))
        cook = uuid.uuid4()
        s.add(
            Node(
                id=cook, type="goal", title="Cook at home more", status="active",
                metadata_={"outcome": "Cook at home more", "weeks": 12,
                           "weekly_minutes": 180, "starts_on": "2026-12-14"},
                **stamps(),
            )
        )  # fmt: skip
        await s.flush()
        s.add(
            Node(
                id=uuid.uuid4(), type="target", title="Cook dinner", status="active",
                metadata_={"goal_id": str(cook), "plan_version": 1, "kind": "action",
                           "rrule": "FREQ=WEEKLY;BYDAY=TU,TH,SU", "est_minutes": 150},
                **stamps(),
            )
        )  # fmt: skip
        for name, area, outcome, why, weeks, minutes in GOALS:
            goal_ids[name] = uuid.uuid4()
            s.add(
                Node(
                    id=goal_ids[name], type="goal", title=outcome, status="active",
                    area_id=areas[area] if area else None,
                    metadata_={"outcome": outcome, "why": why, "weeks": weeks,
                               "weekly_minutes": minutes, "clarify": {"turns": [], "done": True}},
                    **stamps(),
                )
            )  # fmt: skip
    return goal_ids


async def one_plan(
    goal_id: uuid.UUID, *, trim: bool = False, note: str | None = None
) -> tuple[Job, float]:
    async with get_sessionmaker()() as s, s.begin():
        job = await asking.start(
            s, "plan_goal", {"goal_id": str(goal_id), "trim": trim, "note": note}
        )
        job_id = job.id
    root = get_settings().ollama_root
    worker = Worker(
        get_sessionmaker(), lambda: ollama_reachable(root), {"plan_goal": HANDLERS["plan_goal"]}
    )
    started = time.monotonic()
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as s:
        found = await s.get(Job, job_id)
        assert found is not None
        return found, time.monotonic() - started


async def look(goal_id: uuid.UUID, job: Job, weekly: int) -> dict[str, Any]:
    """The live proposal and the checks."""
    problems: list[str] = []
    async with get_sessionmaker()() as s:
        goal = await s.get(Node, goal_id)
        assert goal is not None
        nodes = await proposals.plan_nodes(s, goal)
        task_ids = {str(t) for t in await s.scalars(select(Task.id))}
        metrics = {str(m.id): m for m in await s.scalars(select(Metric))}
        task_titles = {str(t.id): t.title for t in await s.scalars(select(Task))}
    if job.status != "done":
        return {"problems": [f"job {job.status}: {job.error}"], "nodes": [], "goal": goal}
    if job.attempts > 2:
        problems.append(f"{job.attempts} tries")
    for node in nodes:
        meta = node.metadata_
        if meta.get("task_id") and meta["task_id"] not in task_ids:
            problems.append(f"invented task in {node.title!r}")
        if meta.get("metric_id") and meta["metric_id"] not in metrics:
            problems.append(f"invented metric in {node.title!r}")
    milestones = [n for n in nodes if n.type == "milestone"]
    if not 2 <= len(milestones) <= 4:
        problems.append(f"{len(milestones)} milestones")
    planned = plan_minutes([n.metadata_ for n in nodes if n.type == "target"])
    if planned != (job.output or {}).get("planned_minutes"):
        problems.append("hours don't match the job's")
    over = planned > weekly
    if proposals.over_slack(planned, weekly) and not goal.metadata_["proposal"]["over_budget"]:
        problems.append("over budget but not marked")
    if over != goal.metadata_["proposal"]["over_budget"]:
        problems.append("over-budget mark is wrong")
    return {
        "problems": problems,
        "nodes": nodes,
        "goal": goal,
        "planned": planned,
        "metrics": metrics,
        "task_titles": task_titles,
    }


async def edit_over(goal_id: uuid.UUID) -> int:
    """What a person might do on the plan screen: make every action three times as long
    (they stay suggested). Returns the plan's new hours a week."""
    async with get_sessionmaker()() as s, s.begin():
        goal = await s.get(Node, goal_id)
        assert goal is not None
        nodes = await proposals.plan_nodes(s, goal)
        for node in nodes:
            if node.type == "target" and node.metadata_["kind"] == "action":
                node.metadata_ = node.metadata_ | {"est_minutes": node.metadata_["est_minutes"] * 3}
                node.updated_at = datetime.now(UTC)
        return plan_minutes([n.metadata_ for n in nodes if n.type == "target"])


def describe(result: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    nodes = result["nodes"]
    milestones = sorted(
        (n for n in nodes if n.type == "milestone"), key=lambda n: n.metadata_["period_start"]
    )
    lines.append("**Milestones**")
    lines += [
        f"- {m.metadata_['period_start']} → {m.metadata_['period_end']}: {m.title}"
        for m in milestones
    ]
    lines.append("")
    lines.append("**Every week**")
    for n in nodes:
        meta = n.metadata_
        if n.type != "target" or meta["kind"] == "once":
            continue
        if meta["kind"] == "action":
            lines.append(f"- {n.title}: {meta['est_minutes']} min a week ({meta['rrule']})")
        else:
            metric = result["metrics"][meta["metric_id"]]
            target = meta["target"]
            value = target["value"] / 60 if metric.type == "duration" else target["value"]
            unit = "min" if metric.type == "duration" else metric.unit
            lines.append(
                f"- {n.title}: {metric.name} {target['direction'].replace('_', ' ')} "
                f"{value:g} {unit} a {target['per']}; {meta['est_minutes']} min a week"
            )
    lines.append("")
    lines.append("**First week**")
    once = [n for n in nodes if n.type == "target" and n.metadata_["kind"] == "once"]
    for n in once:
        reused = " *(an open task, linked)*" if n.metadata_.get("task_id") else ""
        lines.append(f"- {n.title}: {n.metadata_['est_minutes']} min{reused}")
    if not once:
        lines.append("- *(none)*")
    lines.append("")
    return lines


async def main() -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing: {database} isn't a throwaway database (needs a name ending in _e2e).")
        return 2
    goal_ids = await seed()
    sections: list[list[str]] = []
    passed = 0
    runs = 0
    over_budget_path = False
    for name, _area, outcome, _why, weeks, minutes in GOALS:
        print(f"{name}…", flush=True)
        job, seconds = await one_plan(goal_ids[name])
        result = await look(goal_ids[name], job, minutes)
        runs += 1
        passed += not result["problems"]
        proposal = result["goal"].metadata_.get("proposal", {})
        over_budget_path |= bool(proposal.get("trimmed") or proposal.get("over_budget"))
        print(
            f"  {result.get('planned')} of {minutes} min; problems: {result['problems'] or 'none'}"
        )
        section = [
            f"## {name}: “{outcome}”, {weeks} weeks, {minutes} min a week",
            "",
            f"{seconds:.0f} s, {job.attempts} {'try' if job.attempts == 1 else 'tries'}. "
            f"Planned **{result.get('planned')} of {minutes} min** a week"
            + ("; trimmed once automatically" if proposal.get("trimmed") else "")
            + (
                "; still over, marked over budget (Trim it offered)"
                if proposal.get("over_budget")
                else ""
            )
            + ".",
            "",
        ]
        if result["nodes"]:
            section += describe(result)
        section += [f"- **Problems:** {'; '.join(result['problems']) or 'none'}.", ""]
        if name == "Guitar" and result["nodes"]:
            print(f"  Change: {CHANGE}…", flush=True)
            change_job, change_seconds = await one_plan(goal_ids[name], note=CHANGE)
            changed = await look(goal_ids[name], change_job, minutes)
            days = {
                day
                for n in changed["nodes"]
                if n.type == "target" and n.metadata_["kind"] == "action"
                for day in n.metadata_["rrule"].rpartition("BYDAY=")[2].split(",")
            }
            if days & {"FR", "SA", "SU"} or any(
                "DAILY" in (n.metadata_.get("rrule") or "") for n in changed["nodes"]
            ):
                changed["problems"].append("Change didn't take Fridays and weekends out")
            runs += 1
            passed += not changed["problems"]
            print(f"  problems: {changed['problems'] or 'none'}")
            section += [
                f"### After Change: “{CHANGE}”",
                "",
                f"{change_seconds:.0f} s, {change_job.attempts} "
                f"{'try' if change_job.attempts == 1 else 'tries'}. "
                f"Planned **{changed.get('planned')} of {minutes} min** a week.",
                "",
            ]
            if changed["nodes"]:
                section += describe(changed)
            section += [f"- **Problems:** {'; '.join(changed['problems']) or 'none'}.", ""]
        if name == "Tight week" and result["nodes"]:
            edited = await edit_over(goal_ids[name])
            over_budget_path |= edited > minutes
            print(f"  edited by hand to {edited} min; Trim it…", flush=True)
            trim_job, trim_seconds = await one_plan(goal_ids[name], trim=True)
            trimmed = await look(goal_ids[name], trim_job, minutes)
            if trimmed.get("planned") is not None and trimmed["planned"] >= edited:
                trimmed["problems"].append("Trim it didn't make it lighter")
            runs += 1
            passed += not trimmed["problems"]
            section += [
                f"Then the person made every action three times as long, by hand: "
                f"**{edited} of {minutes} min**, over budget, so the plan screen offers Trim it.",
                "",
            ]
            print(
                f"  {trimmed.get('planned')} of {minutes} min; "
                f"problems: {trimmed['problems'] or 'none'}"
            )
            section += [
                "### After Trim it",
                "",
                f"{trim_seconds:.0f} s, {trim_job.attempts} "
                f"{'try' if trim_job.attempts == 1 else 'tries'}. "
                f"Planned **{trimmed.get('planned')} of {minutes} min** a week"
                + (
                    "; still over, marked over budget"
                    if trimmed["goal"].metadata_["proposal"]["over_budget"]
                    else ""
                )
                + ".",
                "",
            ]
            if trimmed["nodes"]:
                section += describe(trimmed)
            section += [f"- **Problems:** {'; '.join(trimmed['problems']) or 'none'}.", ""]
        sections.append(section)

    s = get_settings()
    lines = [
        "# Plan proposals on the real model (P3-05)",
        "",
        f"Model `{s.llm_model}`, prompt `plan_goal` v2, "
        f"run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `scripts/plan_goal_check.py` on a "
        "throwaway database. The five goals from the conversation check (P3-04), as it left "
        "them, plus the career goal again with a tight week (45 min), which is then edited by "
        "hand until it's over budget, and Trim it pressed. Also running: “Cook at home more” "
        "(3 h given, 2.5 h planned). Open tasks: "
        + ", ".join(f"“{t}”" for t in TASKS)
        + ". Metrics: "
        + ", ".join(f"{t} › {m}" for t, _, m, _, _ in TRACKERS)
        + ".",
        "",
        f"**{passed} of {runs} plans passed** every check: valid on the first or second try, "
        "nothing invented, 2–4 milestones, hours counted in code and within the goal's hours "
        "(+10%) or marked over budget; Trim it lighter than the edit; Change follows what was "
        "said. "
        + (
            "The over-budget path ran (an automatic trim, a plan marked over budget, or an "
            "edit over budget then Trim it)."
            if over_budget_path
            else "**The over-budget path never ran.**"
        ),
        "",
    ]
    for section in sections:
        lines += section
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {REPORT}")
    return 0 if passed == runs and over_budget_path else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
