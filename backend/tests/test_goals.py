"""Goal plans (P3-02): the shared cases, what they mean, and a plan started on a device
arriving whole through sync."""

import copy
import importlib.util
import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.db import get_sessionmaker
from app.models import Edge, Event, Metric, Node, Task
from app.services import goals
from tests.api import make_area, make_metric, make_tracker, new_id
from tests.test_sync import change, push

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("goal_cases", ROOT / "backend/scripts/goal_cases.py")
assert _spec and _spec.loader
goal_cases = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(goal_cases)

CASES: dict[str, Any] = json.loads(
    (ROOT / "frontend/src/lib/goals.cases.json").read_text(encoding="utf-8")
)


def _run(section: str, case: dict[str, Any]) -> dict[str, Any]:
    plan: dict[str, Any] = case.get("plan") or {}
    try:
        if section == "build":
            ops = goals.build(case["draft"], status=case["status"])
        elif section == "start":
            ops = goals.start(plan, today=case["today"], now=case["now"])
        elif section == "pause":
            ops = goals.pause(plan, now=case["now"])
        elif section == "resume":
            ops = goals.resume(plan, today=case["today"])
        elif section == "finish":
            ops = goals.finish(plan, now=case["now"])
        else:
            ops = goals.adjust(plan, case["targets"], today=case["today"], now=case["now"])
    except goals.PlanError as exc:
        return {"error": sorted(e["code"] for e in exc.errors)}
    return {"ops": ops}


def expected(case: dict[str, Any]) -> dict[str, Any]:
    return {k: case[k] for k in ("ops", "error") if k in case}


# ---------------------------------------------------------------- the shared cases


def test_the_cases_file_is_up_to_date() -> None:
    written = (ROOT / "frontend/src/lib/goals.cases.json").read_text(encoding="utf-8")

    assert written == goal_cases.render(goal_cases.build_cases()), (
        "Run `uv run python scripts/goal_cases.py` from backend/ and check the diff."
    )


@pytest.mark.parametrize("case", CASES["per_week"], ids=lambda c: c["rule"])
def test_per_week(case: dict[str, Any]) -> None:
    if case["per_week"] is None:
        assert goals.rule_parts(case["rule"]) is None
    else:
        assert goals.per_week(case["rule"]) == case["per_week"]


@pytest.mark.parametrize("case", CASES["validate"], ids=lambda c: c["name"])
def test_validate(case: dict[str, Any]) -> None:
    assert sorted(e["code"] for e in goals.validate(case["plan"])) == case["errors"]


OP_SECTIONS = ("build", "start", "pause", "resume", "finish", "adjust")


@pytest.mark.parametrize(
    ("section", "case"),
    [(s, c) for s in OP_SECTIONS for c in CASES[s]],
    ids=lambda v: v if isinstance(v, str) else v["name"],
)
def test_ops(section: str, case: dict[str, Any]) -> None:
    assert _run(section, copy.deepcopy(case)) == expected(case)


# ---------------------------------------------------------------- what the cases mean


def ops_of(section: str, name: str) -> list[dict[str, Any]]:
    case = next(c for c in CASES[section] if c["name"] == name)
    return list(case["ops"])


def op(ops: list[dict[str, Any]], table: str, row_id: str) -> dict[str, Any]:
    return next(o for o in ops if o["table"] == table and o["id"] == row_id)


def test_starting_turns_targets_into_tasks_and_metric_targets() -> None:
    ops = ops_of("start", "start a proposal")
    G = goal_cases

    scales = op(ops, "tasks", goals.task_id_for(G.T1))["set"]
    assert (scales["rrule"], scales["starts_on"], scales["est_minutes"]) == (
        "FREQ=WEEKLY;BYDAY=MO,WE,FR",
        G.TODAY,
        30,  # 90 minutes a week over three days
    )
    assert scales["goal_id"] == G.GOAL and scales["area_id"] == G.AREA
    songs = op(ops, "tasks", goals.task_id_for(G.T3))["set"]
    assert (songs["due_date"], songs["rrule"], songs["est_minutes"]) == (G.TODAY, None, 30)
    # An existing task is linked, not copied; undated, it gets the plan's day (it's on Today).
    assert op(ops, "tasks", G.OLD_TASK) == {
        "table": "tasks",
        "id": G.OLD_TASK,
        "create": False,
        "set": {"goal_id": G.GOAL, "due_date": G.TODAY},
    }
    assert not any(o["table"] == "tasks" and o["create"] and o["id"] == G.OLD_TASK for o in ops)
    # A date the person gave it stays.
    dated = ops_of("start", "a linked task keeps the date it has")
    assert op(dated, "tasks", G.OLD_TASK)["set"] == {"goal_id": G.GOAL}
    # The metric's target is set, and its earlier one remembered.
    assert op(ops, "metrics", G.METRIC)["set"]["target"]["value"] == 1800
    practice = op(ops, "nodes", G.T2)["set"]["metadata"]
    assert practice["previous_target"] == G.DURATION_TARGET
    goal = op(ops, "nodes", G.GOAL)["set"]
    assert (goal["status"], goal["metadata"]["starts_on"]) == ("active", G.TODAY)
    assert ops[-1]["set"]["kind"] == "plan_committed"


def test_pausing_and_finishing_put_the_metrics_earlier_target_back() -> None:
    G = goal_cases
    for section, name in (("pause", "pause a running goal"), ("finish", "finish a running goal")):
        ops = ops_of(section, name)
        assert op(ops, "metrics", G.METRIC)["set"]["target"] == G.DURATION_TARGET
        assert op(ops, "tasks", goals.task_id_for(G.T1))["set"] == {"status": "archived"}
        # One-off tasks are the person's to finish; they stay.
        assert not any(o["id"] in (goals.task_id_for(G.T3), G.OLD_TASK) for o in ops)


def test_finishing_a_paused_goal_only_marks_it_done() -> None:
    ops = ops_of("finish", "finish a paused goal")

    assert len(ops) == 1
    assert ops[0]["set"]["status"] == "archived"
    assert ops[0]["set"]["metadata"]["paused_at"] is None


def test_adjust_keeps_edits_drops_whats_left_out_and_starts_new_targets() -> None:
    G = goal_cases
    ops = ops_of("adjust", "adjust a running goal")

    assert op(ops, "nodes", G.GOAL)["set"]["metadata"]["plan_version"] == 2
    assert op(ops, "nodes", G.T3)["set"] == {"status": "archived"}
    assert op(ops, "tasks", goals.task_id_for(G.T3))["set"] == {"status": "archived"}
    assert op(ops, "tasks", goals.task_id_for(G.T1))["set"]["est_minutes"] == 30  # 120 over 4
    recording = op(ops, "tasks", goals.task_id_for(G.T5))["set"]
    assert (recording["due_date"], recording["est_minutes"]) == ("2027-01-15", 45)
    assert ops[-1]["set"]["payload"] == {"plan_version": 2}


def test_adjust_before_starting_makes_no_tasks() -> None:
    ops = ops_of("adjust", "adjust a plan before it starts")

    assert not any(o["table"] in ("tasks", "metrics") for o in ops)


@pytest.mark.parametrize(
    ("rule", "weekly", "each"),
    [("FREQ=DAILY", 210, 30), ("FREQ=WEEKLY;BYDAY=MO,TH", 45, 23), ("FREQ=WEEKLY", 0, None)],
)
def test_a_recurring_tasks_length(rule: str, weekly: int, each: int | None) -> None:
    assert goals.minutes_each(weekly, rule) == each


# ---------------------------------------------------------------- through sync

T0 = datetime.now(UTC) - timedelta(days=1)  # in the past, so sync never clamps it


class Device:
    """What a device's store holds, applying ops as `lib/goals.ts` and the repository do."""

    def __init__(self) -> None:
        self.rows: dict[tuple[str, str], dict[str, Any]] = {}
        self.minute = 0

    def stamp(self) -> str:
        self.minute += 1
        return (T0 + timedelta(minutes=self.minute)).isoformat()

    def changes(self, ops: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for o in ops:
            key = (o["table"], o["id"])
            when = self.stamp()
            if o["create"]:
                row = {"id": o["id"], "created_at": when, "origin_device": "phone"} | o["set"]
            else:
                row = self.rows[key] | o["set"]
                # As the repository's nextTimestamp: an edit is always later than the row.
                before = datetime.fromisoformat(str(row["updated_at"]).replace("Z", "+00:00"))
                when = max(when, (before + timedelta(seconds=1)).isoformat())
            row["updated_at"] = when
            self.rows[key] = row
            out.append(change(o["table"], row))
        return out

    def add(self, table: str, row: dict[str, Any]) -> None:
        self.rows[(table, str(row["id"]))] = dict(row)


async def test_a_plan_written_and_started_offline_arrives_whole(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)
    tracker = await make_tracker(auth_client, area["id"])
    metric = await make_metric(
        auth_client, tracker["id"], target={"value": 900, "per": "day", "direction": "at_least"}
    )
    old_task = await auth_client.post(
        "/api/tasks", json={"id": new_id(), "title": "Restring the guitar"}
    )
    assert old_task.status_code == 201, old_task.text
    device = Device()
    device.add("metrics", metric)
    device.add("tasks", old_task.json())

    goal_id, scales, practice, restring = new_id(), new_id(), new_id(), new_id()
    draft = {
        "goal": {
            "id": goal_id,
            "title": "Play three songs",
            "area_id": area["id"],
            "metadata": {"outcome": "Play three songs", "weeks": 13, "weekly_minutes": 300},
        },
        "milestones": [],
        "targets": [
            {
                "id": scales,
                "title": "Practice scales",
                "metadata": {
                    "goal_id": goal_id,
                    "plan_version": 1,
                    "kind": "action",
                    "rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR",
                    "est_minutes": 90,
                },
            },
            {
                "id": practice,
                "title": "Guitar practice",
                "metadata": {
                    "goal_id": goal_id,
                    "plan_version": 1,
                    "kind": "metric",
                    "metric_id": metric["id"],
                    "target": {"value": 1800, "per": "day", "direction": "at_least"},
                    "est_minutes": 120,
                },
            },
            {
                "id": restring,
                "title": "Restring the guitar",
                "metadata": {
                    "goal_id": goal_id,
                    "plan_version": 1,
                    "kind": "once",
                    "task_id": old_task.json()["id"],
                    "est_minutes": 20,
                },
            },
        ],
        "metrics": [metric],
    }
    built = goals.build(draft, status="active")
    plan_changes = device.changes(built)
    plan = {
        "goal": device.rows[("nodes", goal_id)],
        "milestones": [],
        "targets": [device.rows[("nodes", t)] for t in (scales, practice, restring)],
        "metrics": [device.rows[("metrics", metric["id"])]],
        "tasks": [device.rows[("tasks", old_task.json()["id"])]],
    }
    start_changes = device.changes(goals.start(plan, today="2026-12-28", now=device.stamp()))

    # Offline, all of it waited in the outbox; now it syncs in one batch.
    result = await push(auth_client, *plan_changes, *start_changes)

    assert result["rejected"] == []
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, uuid.UUID(goal_id))
        assert goal is not None
        assert (goal.status, goal.metadata_["starts_on"]) == ("active", "2026-12-28")
        task = await session.get(Task, uuid.UUID(goals.task_id_for(scales)))
        assert task is not None
        assert (task.rrule, task.est_minutes, str(task.goal_id)) == (
            "FREQ=WEEKLY;BYDAY=MO,WE,FR",
            30,
            goal_id,
        )
        kept = await session.get(Task, uuid.UUID(old_task.json()["id"]))
        assert kept is not None and str(kept.goal_id) == goal_id
        stored_metric = await session.get(Metric, uuid.UUID(metric["id"]))
        assert stored_metric is not None and stored_metric.target is not None
        assert stored_metric.target["value"] == 1800
        target = await session.get(Node, uuid.UUID(practice))
        assert target is not None
        assert target.metadata_["previous_target"]["value"] == 900
        assert target.metadata_["processed"] is False  # the laptop's own key stays
        edges = (await session.scalars(select(Edge).where(Edge.dst == goal.id))).all()
        assert {(str(e.src), e.type) for e in edges} == {
            (scales, "part_of"),
            (practice, "part_of"),
            (restring, "part_of"),
        }
        event = (await session.scalars(select(Event).where(Event.kind == "plan_committed"))).one()
        assert (str(event.node_id), event.payload) == (goal_id, {"plan_version": 1})


async def test_a_plan_written_line_by_line_on_the_plan_screen_is_accepted(
    auth_client: AsyncClient,
) -> None:
    """P3-07's Write a plan yourself: a draft finished by hand (the conversation never ended),
    lines added one at a time with their links, one taken out again, then Start."""
    # Every column a device's node row carries (`startDraftGoal`, `addLine`).
    columns = {
        "body": None,
        "status": "active",
        "area_id": None,
        "private": False,
        "source_url": None,
    }
    device = Device()
    goal_id, keep, drop, once = new_id(), new_id(), new_id(), new_id()
    draft = device.changes(
        [
            {
                "table": "nodes",
                "id": goal_id,
                "create": True,
                "set": columns
                | {
                    "type": "goal",
                    "title": "New goal",
                    "metadata": {"draft": True, "clarify": {"turns": [], "done": False}},
                },
            }
        ]
    )
    whole = device.changes(
        [
            {
                "table": "nodes",
                "id": goal_id,
                "create": False,
                "set": {
                    "title": "Run 5 km",
                    "metadata": {
                        "draft": False,
                        "clarify": {"turns": [], "done": False},
                        "outcome": "Run 5 km",
                        "weeks": 8,
                        "weekly_minutes": 180,
                    },
                },
            }
        ]
    )

    def line(target_id: str, title: str, meta: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {
                "table": "nodes",
                "id": target_id,
                "create": True,
                "set": columns
                | {
                    "type": "target",
                    "title": title,
                    "metadata": {"goal_id": goal_id, "plan_version": 1} | meta,
                },
            },
            {
                "table": "edges",
                "id": goals.part_of_id(target_id, goal_id),
                "create": True,
                "set": {"src": target_id, "dst": goal_id, "type": "part_of", "status": "manual"},
            },
        ]

    run = {"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=TU,TH", "est_minutes": 80}
    lines = device.changes(
        line(keep, "Run", run)
        + line(drop, "Swim", run)
        + line(once, "Buy shoes", {"kind": "once", "est_minutes": 30})
    )
    gone = device.stamp()
    removed = device.changes(
        [
            {"table": "nodes", "id": drop, "create": False, "set": {"deleted_at": gone}},
            {
                "table": "edges",
                "id": goals.part_of_id(drop, goal_id),
                "create": False,
                "set": {"deleted_at": gone},
            },
        ]
    )
    plan = {
        "goal": device.rows[("nodes", goal_id)],
        "milestones": [],
        "targets": [device.rows[("nodes", t)] for t in (keep, once)],
        "metrics": [],
        "tasks": [],
    }
    started = device.changes(goals.start(plan, today="2026-12-29", now=device.stamp()))

    result = await push(auth_client, *draft, *whole, *lines, *removed, *started)

    assert result["rejected"] == []
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, uuid.UUID(goal_id))
        assert goal is not None and goal.metadata_["starts_on"] == "2026-12-29"
        swim = await session.get(Node, uuid.UUID(drop))
        assert swim is not None and swim.deleted_at is not None
        tasks = (await session.scalars(select(Task).where(Task.goal_id == goal.id))).all()
        assert sorted(t.title for t in tasks) == ["Buy shoes", "Run"]


def undo_of(device: Device, ops: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """As `undoOf` in lib/goals.ts: each updated field's value before the ops, in reverse."""
    undo = []
    for o in ops:
        row = device.rows[(o["table"], o["id"])]
        undo.append({**o, "create": False, "set": {k: row.get(k) for k in o["set"]}})
    return undo[::-1]


async def test_pause_resume_finish_and_undo_sync_one_by_one(auth_client: AsyncClient) -> None:
    """P3-08's ⋯ menu, used offline: each change waits on the device and syncs later, as its own
    batch. Undo of Finish is ordinary later edits, and the laptop takes them."""
    area = await make_area(auth_client)
    tracker = await make_tracker(auth_client, area["id"])
    metric = await make_metric(
        auth_client, tracker["id"], target={"value": 900, "per": "day", "direction": "at_least"}
    )
    device = Device()
    device.add("metrics", metric)
    goal_id, run, practice = new_id(), new_id(), new_id()
    draft = {
        "goal": {
            "id": goal_id,
            "title": "Run 5 km",
            "area_id": area["id"],
            "metadata": {"outcome": "Run 5 km", "weeks": 8, "weekly_minutes": 300},
        },
        "milestones": [],
        "targets": [
            {
                "id": run,
                "title": "Run",
                "metadata": {
                    "goal_id": goal_id,
                    "plan_version": 1,
                    "kind": "action",
                    "rrule": "FREQ=WEEKLY;BYDAY=TU,TH",
                    "est_minutes": 80,
                },
            },
            {
                "id": practice,
                "title": "Stretch",
                "metadata": {
                    "goal_id": goal_id,
                    "plan_version": 1,
                    "kind": "metric",
                    "metric_id": metric["id"],
                    "target": {"value": 1800, "per": "day", "direction": "at_least"},
                    "est_minutes": 60,
                },
            },
        ],
        "metrics": [metric],
    }
    built = device.changes(goals.build(draft, status="active"))

    def plan() -> dict[str, Any]:
        return {
            "goal": device.rows[("nodes", goal_id)],
            "milestones": [],
            "targets": [device.rows[("nodes", t)] for t in (run, practice)],
            "metrics": [device.rows[("metrics", metric["id"])]],
            "tasks": [r for (table, _), r in device.rows.items() if table == "tasks"],
        }

    started = device.changes(goals.start(plan(), today="2026-12-28", now=device.stamp()))
    assert (await push(auth_client, *built, *started))["rejected"] == []
    task_id = goals.task_id_for(run)

    async def laptop() -> tuple[Node, Task, Metric]:
        async with get_sessionmaker()() as session:
            goal = await session.get(Node, uuid.UUID(goal_id))
            task = await session.get(Task, uuid.UUID(task_id))
            stored = await session.get(Metric, uuid.UUID(metric["id"]))
            assert goal is not None and task is not None and stored is not None
            return goal, task, stored

    paused = device.changes(goals.pause(plan(), now=device.stamp()))
    assert (await push(auth_client, *paused))["rejected"] == []
    goal, task, stored = await laptop()
    assert goal.metadata_["paused_at"] is not None
    assert task.status == "archived"
    assert stored.target is not None and stored.target["value"] == 900

    resumed = device.changes(goals.resume(plan(), today="2026-12-30"))
    assert (await push(auth_client, *resumed))["rejected"] == []
    goal, task, stored = await laptop()
    assert goal.metadata_.get("paused_at") is None
    assert task.status == "open"
    assert stored.target is not None and stored.target["value"] == 1800

    finish_ops = goals.finish(plan(), now=device.stamp())
    undo = undo_of(device, finish_ops)
    finished = device.changes(finish_ops)
    assert (await push(auth_client, *finished))["rejected"] == []
    goal, task, stored = await laptop()
    assert goal.status == "archived" and goal.metadata_["finished_at"] is not None
    assert task.status == "archived"

    undone = device.changes(undo)
    assert (await push(auth_client, *undone))["rejected"] == []
    goal, task, stored = await laptop()
    assert goal.status == "active" and goal.metadata_.get("finished_at") is None
    assert task.status == "open"
    assert stored.target is not None and stored.target["value"] == 1800


async def test_a_draft_goal_deleted_and_brought_back_syncs(auth_client: AsyncClient) -> None:
    """A draft left alone is deleted as a tombstone (follow-up 5); Undo clears it again."""
    device = Device()
    goal_id = new_id()
    columns = {
        "body": None,
        "status": "active",
        "area_id": None,
        "private": False,
        "source_url": None,
    }
    created = device.changes(
        [
            {
                "table": "nodes",
                "id": goal_id,
                "create": True,
                "set": columns
                | {
                    "type": "goal",
                    "title": "New goal",
                    "metadata": {"draft": True, "clarify": {"turns": [], "done": False}},
                },
            }
        ]
    )
    delete = [
        {"table": "nodes", "id": goal_id, "create": False, "set": {"deleted_at": device.stamp()}}
    ]
    undo = undo_of(device, delete)
    deleted = device.changes(delete)
    assert (await push(auth_client, *created, *deleted))["rejected"] == []
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, uuid.UUID(goal_id))
        assert goal is not None and goal.deleted_at is not None

    assert (await push(auth_client, *device.changes(undo)))["rejected"] == []
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, uuid.UUID(goal_id))
        assert goal is not None and goal.deleted_at is None


async def test_a_plan_nodes_metadata_is_checked(auth_client: AsyncClient) -> None:
    row = {
        "id": new_id(),
        "type": "goal",
        "title": "Run 5 km",
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
        "metadata": {"outcome": "Run 5 km", "weeks": 0, "weekly_minutes": 120},
    }

    result = await push(auth_client, change("nodes", row))

    assert result["accepted"] == []
    assert result["rejected"][0]["reason"].startswith("metadata: weeks")


async def test_other_nodes_still_ignore_unknown_metadata(auth_client: AsyncClient) -> None:
    row: dict[str, Any] = {
        "id": new_id(),
        "type": "note",
        "title": "A thought",
        "body": "A thought",
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
        "metadata": {"weeks": 3, "summary": "made up"},
    }

    await push(auth_client, change("nodes", row))

    async with get_sessionmaker()() as session:
        node = await session.get(Node, uuid.UUID(row["id"]))
        assert node is not None
        assert "weeks" not in node.metadata_ and "summary" not in node.metadata_


async def test_a_plan_event_needs_a_goal(auth_client: AsyncClient) -> None:
    note = {
        "id": new_id(),
        "type": "note",
        "title": "Not a goal",
        "body": "Not a goal",
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
    }
    event = {
        "id": new_id(),
        "kind": "plan_committed",
        "node_id": note["id"],
        "payload": {"plan_version": 1},
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
    }

    result = await push(
        auth_client,
        change("nodes", note),
        change("events", event),
        change("events", event | {"id": new_id(), "payload": {"plan_version": 0}}),
    )

    reasons = [r["reason"] for r in result["rejected"]]
    assert any("isn't a goal" in r for r in reasons)
    assert any("plan_version" in r for r in reasons)
