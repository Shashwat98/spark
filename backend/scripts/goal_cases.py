"""Write frontend/src/lib/goals.cases.json: the goal plan cases both sides must pass (P3-02).

The inputs are written here; the expected outputs come from `app.services.goals` and are
checked by eye when they change (`git diff`), and by meaning in `tests/test_goals.py`.
States after a step (a started plan, a paused one) are made by applying that step's ops,
so they can't be hand-written wrong. The TypeScript twin must produce the same outputs.

Run from backend/: uv run python scripts/goal_cases.py
"""

import copy
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from app.services import goals

OUT = Path(__file__).resolve().parents[2] / "frontend/src/lib/goals.cases.json"

TODAY = "2026-12-28"  # a Monday
NOW = "2026-12-28T09:00:00.000Z"
LATER = "2027-01-11T20:00:00.000Z"
LATER_DAY = "2027-01-11"


def uid(n: int) -> str:
    return f"00000000-0000-4000-8000-{n:012d}"


AREA, GOAL, M1, M2, T1, T2, T3, T4, T5 = (uid(n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 9))
METRIC, SCALE, OLD_TASK = uid(20), uid(21), uid(30)

DURATION_TARGET = {"value": 900, "per": "day", "direction": "at_least"}


def target(n: str, title: str, **meta: Any) -> dict[str, Any]:
    return {
        "id": n,
        "type": "target",
        "title": title,
        "status": "suggested",
        "deleted_at": None,
        "metadata": {"goal_id": GOAL, "plan_version": 1, "processed": False} | meta,
    }


def guitar() -> dict[str, Any]:
    return {
        "goal": {
            "id": GOAL,
            "type": "goal",
            "title": "Play three songs start to finish",
            "area_id": AREA,
            "status": "suggested",
            "deleted_at": None,
            "metadata": {
                "outcome": "Play three songs start to finish",
                "why": "To play for friends",
                "weeks": 13,
                "weekly_minutes": 300,
                "plan_version": 1,
                "processed": False,
            },
        },
        "milestones": [
            {
                "id": M1,
                "type": "milestone",
                "title": "Clean chord changes",
                "status": "suggested",
                "deleted_at": None,
                "metadata": {
                    "goal_id": GOAL,
                    "plan_version": 1,
                    "period_start": "2027-01-01",
                    "period_end": "2027-01-31",
                },
            },
            {
                "id": M2,
                "type": "milestone",
                "title": "First song end to end",
                "status": "suggested",
                "deleted_at": None,
                "metadata": {
                    "goal_id": GOAL,
                    "plan_version": 1,
                    "period_start": "2027-02-01",
                    "period_end": "2027-02-28",
                },
            },
        ],
        "targets": [
            target(
                T1,
                "Practice scales",
                kind="action",
                rrule="FREQ=WEEKLY;BYDAY=MO,WE,FR",
                est_minutes=90,
                milestone_id=M1,
            ),
            target(
                T2,
                "Guitar practice",
                kind="metric",
                metric_id=METRIC,
                target={"value": 1800, "per": "day", "direction": "at_least"},
                est_minutes=120,
            ),
            target(T3, "Pick the three songs", kind="once", est_minutes=30),
            target(T4, "Restring the guitar", kind="once", task_id=OLD_TASK, est_minutes=20),
        ],
        "metrics": [
            {"id": METRIC, "type": "duration", "target": DURATION_TARGET, "deleted_at": None},
            {"id": SCALE, "type": "scale", "target": None, "deleted_at": None},
        ],
        "tasks": [{"id": OLD_TASK, "status": "open", "goal_id": None, "deleted_at": None}],
    }


# ---------------------------------------------------------------- applying ops to a plan


def apply(plan: dict[str, Any], ops: list[dict[str, Any]]) -> dict[str, Any]:
    """The plan as it would read after these ops (what the device's store would hold)."""
    plan = copy.deepcopy(plan)
    nodes = {r["id"]: r for r in [plan["goal"], *plan["milestones"], *plan["targets"]]}
    tables = {
        "metrics": {r["id"]: r for r in plan["metrics"]},
        "tasks": {r["id"]: r for r in plan["tasks"]},
    }
    for op in ops:
        if op["table"] == "nodes":
            if op["create"]:
                row = {"id": op["id"], "deleted_at": None} | copy.deepcopy(op["set"])
                plan["targets"].append(row)  # only targets are created on a built plan
                nodes[op["id"]] = row
            else:
                nodes[op["id"]].update(copy.deepcopy(op["set"]))
        elif op["table"] in tables:
            rows = tables[op["table"]]
            if op["create"]:
                row = {"id": op["id"], "deleted_at": None} | copy.deepcopy(op["set"])
                rows[op["id"]] = row
                plan[op["table"]].append(row)
            else:
                rows[op["id"]].update(copy.deepcopy(op["set"]))
    return plan


def outcome(run: Callable[[], list[dict[str, Any]]]) -> dict[str, Any]:
    try:
        return {"ops": run()}
    except goals.PlanError as exc:
        return {"error": sorted(e["code"] for e in exc.errors)}


def with_target(plan: dict[str, Any], target_id: str, **meta: Any) -> dict[str, Any]:
    plan = copy.deepcopy(plan)
    for row in plan["targets"]:
        if row["id"] == target_id:
            row["metadata"] |= meta
    return plan


# ---------------------------------------------------------------- the cases


def build_cases() -> dict[str, Any]:
    fresh = guitar()
    # The person had already put the linked task on a day of their own (P3-07).
    dated = copy.deepcopy(fresh)
    dated["tasks"][0]["due_date"] = "2027-01-04"
    started = apply(fresh, goals.start(fresh, today=TODAY, now=NOW))
    paused = apply(started, goals.pause(started, now=LATER))
    # While paused, the person set their own target on the metric.
    paused_edited = copy.deepcopy(paused)
    paused_edited["metrics"][0]["target"] = {"value": 1200, "per": "day", "direction": "at_least"}
    # An adjust while paused adds a recurring action: it gets its task on resume.
    added: list[dict[str, Any]] = [
        {"id": T1},
        {"id": T2},
        {
            "id": T5,
            "title": "Play along with a recording",
            "metadata": {"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=SU", "est_minutes": 30},
        },
    ]
    paused_adjusted = apply(paused, goals.adjust(paused, added, today=LATER_DAY, now=LATER))

    # Slots (P3-13): each action with its place in the week, as the device hands them to Start.
    slotted = with_target(fresh, T1, start_time="19:00")
    slotted = with_target(slotted, T3, start_time="18:30", due_date="2026-12-30")
    slotted = with_target(slotted, T4, start_time="20:00", due_date="2026-12-31")
    times_off = copy.deepcopy(slotted)
    times_off["goal"]["metadata"]["give_times"] = False
    own_time = copy.deepcopy(slotted)
    own_time["tasks"][0] |= {"due_date": "2027-01-04", "start_time": "07:30:00"}
    running_slots = apply(slotted, goals.start(slotted, today=TODAY, now=NOW))
    carried: list[dict[str, Any]] = [
        {
            "id": T1,
            "metadata": {
                "est_minutes": 60,
                "full": {"rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR", "est_minutes": 90},
            },
        },
        {"id": T2},
        {"id": T3, "metadata": {"due_date": "2027-01-19", "start_time": "18:30"}},
        {"id": T4, "metadata": {"due_date": "2027-01-18", "start_time": None}},
        {
            "id": T5,
            "title": "Record one song",
            "metadata": {
                "kind": "once",
                "due_date": "2027-01-20",
                "start_time": "18:00",
                "est_minutes": 45,
            },
        },
    ]

    bad_goal = copy.deepcopy(fresh)
    del bad_goal["goal"]["metadata"]["weeks"]
    coloured = copy.deepcopy(fresh)
    coloured["goal"]["metadata"]["colour"] = "fig"
    odd_colour = copy.deepcopy(fresh)
    odd_colour["goal"]["metadata"]["colour"] = "red"
    draft_goal = copy.deepcopy(fresh)
    draft_goal["goal"]["metadata"] |= {"draft": True, "clarify": {"turns": [], "done": False}}
    del draft_goal["goal"]["metadata"]["weekly_minutes"]
    turn = {
        "question": "How many hours a week can you give this?",
        "asks": "weekly_hours",
        "replies": ["3–5 h", "6–8 h", "10 or more"],
        "answer": "6–8 h",
    }
    talking = copy.deepcopy(draft_goal)
    talking["goal"]["metadata"]["clarify"]["turns"] = [turn, turn | {"answer": None}]
    too_long = copy.deepcopy(draft_goal)
    too_long["goal"]["metadata"]["clarify"]["turns"] = [turn] * 7
    other_goal_milestone = copy.deepcopy(fresh)
    other_goal_milestone["milestones"][1]["metadata"]["goal_id"] = uid(99)

    validate = [
        ("a whole plan is fine", fresh),
        ("a goal needs its timeframe", bad_goal),
        ("a goal can have a palette colour", coloured),
        ("and only a palette colour", odd_colour),
        ("a goal still being talked through has no plan yet", draft_goal),
        ("a draft keeps its conversation", talking),
        ("a conversation has at most 6 questions", too_long),
        (
            "a metric target needs a metric that takes targets",
            with_target(fresh, T2, metric_id=SCALE),
        ),
        ("a missing metric", with_target(fresh, T2, metric_id=uid(98))),
        ("plan actions repeat daily or weekly", with_target(fresh, T1, rrule="FREQ=MONTHLY")),
        ("a target's milestone is in the plan", with_target(fresh, T1, milestone_id=uid(97))),
        ("a milestone belongs to this goal", other_goal_milestone),
        ("actions with slots are fine", slotted),
        ("a slot is a time of day", with_target(fresh, T1, start_time="19:00:00")),
        ("a metric target has no slot", with_target(fresh, T2, start_time="19:00")),
        ("a cleared slot is fine", with_target(fresh, T1, no_time=True)),
        ("a cleared slot has no time", with_target(slotted, T1, no_time=True)),
        ("a one-off action doesn't repeat", with_target(fresh, T3, rrule="FREQ=DAILY")),
    ]
    rules = [
        "FREQ=DAILY",
        "FREQ=WEEKLY;BYDAY=MO,WE,FR",
        "FREQ=WEEKLY",
        "FREQ=WEEKLY;INTERVAL=2;BYDAY=TU,TH",
        "FREQ=DAILY;INTERVAL=2",
        "FREQ=MONTHLY",
        "FREQ=DAILY;BYDAY=MO",
        "FREQ=WEEKLY;BYDAY=MO,MO",
        "FREQ=WEEKLY;BYHOUR=9",
        "FREQ=WEEKLY;INTERVAL=0",
    ]

    hand_written: dict[str, Any] = {
        "goal": {
            "id": GOAL,
            "title": "Run 5 km",
            "area_id": None,
            "metadata": {"outcome": "Run 5 km", "weeks": 8, "weekly_minutes": 180},
        },
        "milestones": [],
        "targets": [
            {
                "id": T1,
                "title": "Run",
                "metadata": {
                    "goal_id": GOAL,
                    "plan_version": 1,
                    "kind": "action",
                    "rrule": "FREQ=WEEKLY;BYDAY=TU,TH,SA",
                    "est_minutes": 120,
                },
            }
        ],
        "metrics": [],
    }
    bad_draft = copy.deepcopy(hand_written)
    bad_draft["targets"][0]["metadata"]["rrule"] = "FREQ=YEARLY"

    adjust_targets: list[dict[str, Any]] = [
        {
            "id": T1,
            "metadata": {"rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR,SA", "est_minutes": 120},
        },
        {"id": T2, "metadata": {"target": {"value": 2400, "per": "day", "direction": "at_least"}}},
        {"id": T4},
        {
            "id": T5,
            "title": "Record one song",
            "metadata": {"kind": "once", "due_date": "2027-01-15", "est_minutes": 45},
        },
    ]

    # Use the lighter week (P3-09): fewer days, and the full shape remembered.
    lighter_targets: list[dict[str, Any]] = [
        {
            "id": T1,
            "metadata": {
                "rrule": "FREQ=WEEKLY;BYDAY=MO,FR",
                "est_minutes": 60,
                "full": {"rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR", "est_minutes": 90},
            },
        },
        {"id": T2},
        {"id": T4},
    ]
    once_full = [{"id": T3, "metadata": {"full": {"est_minutes": 30}}}, {"id": T1}, {"id": T2}]

    cases = {
        "_about": "Written by backend/scripts/goal_cases.py; don't edit by hand (P3-02).",
        "per_week": [
            {"rule": r, "per_week": goals.per_week(r) if goals.rule_parts(r) else None}
            for r in rules
        ],
        "validate": [
            {"name": name, "plan": plan, "errors": sorted(e["code"] for e in goals.validate(plan))}
            for name, plan in validate
        ],
        "build": [
            {"name": "a plan written by hand", "draft": hand_written, "status": "active"}
            | outcome(lambda: goals.build(hand_written, status="active")),
            {"name": "the laptop's proposal", "draft": hand_written, "status": "suggested"}
            | outcome(lambda: goals.build(hand_written, status="suggested")),
            {"name": "a bad draft is refused", "draft": bad_draft, "status": "active"}
            | outcome(lambda: goals.build(bad_draft, status="active")),
        ],
        "start": [
            {"name": "start a proposal", "plan": fresh, "today": TODAY, "now": NOW}
            | outcome(lambda: goals.start(fresh, today=TODAY, now=NOW)),
            {
                "name": "a linked task keeps the date it has",
                "plan": dated,
                "today": TODAY,
                "now": NOW,
            }
            | outcome(lambda: goals.start(dated, today=TODAY, now=NOW)),
            {"name": "slots become the tasks' times", "plan": slotted, "today": TODAY, "now": NOW}
            | outcome(lambda: goals.start(slotted, today=TODAY, now=NOW)),
            {
                "name": "Give these times in my week off leaves them untimed",
                "plan": times_off,
                "today": TODAY,
                "now": NOW,
            }
            | outcome(lambda: goals.start(times_off, today=TODAY, now=NOW)),
            {
                "name": "a linked task keeps the time it has",
                "plan": own_time,
                "today": TODAY,
                "now": NOW,
            }
            | outcome(lambda: goals.start(own_time, today=TODAY, now=NOW)),
            {"name": "starting twice does nothing", "plan": started, "today": TODAY, "now": NOW}
            | outcome(lambda: goals.start(started, today=TODAY, now=NOW)),
            {
                "name": "an invalid plan doesn't start",
                "plan": with_target(fresh, T1, rrule="FREQ=MONTHLY"),
                "today": TODAY,
                "now": NOW,
            }
            | outcome(
                lambda: goals.start(
                    with_target(fresh, T1, rrule="FREQ=MONTHLY"), today=TODAY, now=NOW
                )
            ),
            {"name": "a draft goal doesn't start", "plan": draft_goal, "today": TODAY, "now": NOW}
            | outcome(lambda: goals.start(draft_goal, today=TODAY, now=NOW)),
        ],
        "pause": [
            {"name": "pause a running goal", "plan": started, "now": LATER}
            | outcome(lambda: goals.pause(started, now=LATER)),
            {"name": "pausing twice does nothing", "plan": paused, "now": LATER}
            | outcome(lambda: goals.pause(paused, now=LATER)),
            {"name": "a plan not started can't pause", "plan": fresh, "now": LATER}
            | outcome(lambda: goals.pause(fresh, now=LATER)),
        ],
        "resume": [
            {"name": "resume a paused goal", "plan": paused_edited, "today": LATER_DAY}
            | outcome(lambda: goals.resume(paused_edited, today=LATER_DAY)),
            {
                "name": "an action added while paused gets its task on resume",
                "plan": paused_adjusted,
                "today": LATER_DAY,
            }
            | outcome(lambda: goals.resume(paused_adjusted, today=LATER_DAY)),
            {"name": "a running goal doesn't resume", "plan": started, "today": LATER_DAY}
            | outcome(lambda: goals.resume(started, today=LATER_DAY)),
        ],
        "finish": [
            {"name": "finish a running goal", "plan": started, "now": LATER}
            | outcome(lambda: goals.finish(started, now=LATER)),
            {"name": "finish a paused goal", "plan": paused, "now": LATER}
            | outcome(lambda: goals.finish(paused, now=LATER)),
            {"name": "a plan not started can't finish", "plan": fresh, "now": LATER}
            | outcome(lambda: goals.finish(fresh, now=LATER)),
        ],
        "adjust": [
            {
                "name": "adjust a running goal",
                "plan": started,
                "targets": adjust_targets,
                "today": LATER_DAY,
                "now": LATER,
            }
            | outcome(lambda: goals.adjust(started, adjust_targets, today=LATER_DAY, now=LATER)),
            {
                "name": "adjust a plan before it starts",
                "plan": fresh,
                "targets": adjust_targets,
                "today": LATER_DAY,
                "now": LATER,
            }
            | outcome(lambda: goals.adjust(fresh, adjust_targets, today=LATER_DAY, now=LATER)),
            {
                "name": "a target keeps its kind",
                "plan": started,
                "targets": [{"id": T3, "metadata": {"kind": "action"}}],
                "today": LATER_DAY,
                "now": LATER,
            }
            | outcome(
                lambda: goals.adjust(
                    started,
                    [{"id": T3, "metadata": {"kind": "action"}}],
                    today=LATER_DAY,
                    now=LATER,
                )
            ),
            {
                "name": "a lighter week remembers the full shape",
                "plan": started,
                "targets": lighter_targets,
                "today": LATER_DAY,
                "now": LATER,
            }
            | outcome(lambda: goals.adjust(started, lighter_targets, today=LATER_DAY, now=LATER)),
            {
                "name": "a lighter week keeps the slot; carried and new one-offs get theirs",
                "plan": running_slots,
                "targets": carried,
                "today": LATER_DAY,
                "now": LATER,
            }
            | outcome(lambda: goals.adjust(running_slots, carried, today=LATER_DAY, now=LATER)),
            {
                "name": "a one-off has no full shape",
                "plan": started,
                "targets": once_full,
                "today": LATER_DAY,
                "now": LATER,
            }
            | outcome(lambda: goals.adjust(started, once_full, today=LATER_DAY, now=LATER)),
        ],
    }
    return cases


def render(cases: dict[str, Any]) -> str:
    return json.dumps(cases, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    OUT.write_text(render(build_cases()), encoding="utf-8", newline="\n")  # LF on Windows too
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
