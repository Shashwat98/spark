"""Weekly adjust (P3-09, D-107): the `adjust_note` and `lighten_week` jobs, their checks, and
a lighter week written on the device arriving through sync. Ollama is the fake from
test_pipeline."""

import json
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from httpx import AsyncClient

from app.db import get_sessionmaker
from app.models import Metric, Node, Task
from app.services import goal_adjust as adjust
from app.services import goals
from app.stats import goals as stats
from tests.api import make_area, make_metric, make_tracker, new_id
from tests.test_goals import Device
from tests.test_pipeline import FakeOllama, ollama
from tests.test_search import run
from tests.test_sync import change, push

__all__ = ["ollama"]  # the fixture

TODAY = datetime.now().date()
THIS_MONDAY = stats.week_start_of(TODAY)
LAST_MONDAY = THIS_MONDAY - timedelta(days=7)
STARTED = LAST_MONDAY - timedelta(days=7)  # so last week is week 2


def prompt_text(chat: dict[str, Any]) -> str:
    return "\n".join(m["content"] for m in chat["messages"])


async def running_goal(
    client: AsyncClient, *, metric: dict[str, Any] | None = None, quiet: bool = False
) -> dict[str, Any]:
    """A goal started two weeks ago: runs Mon/Wed/Fri (40 min each), a one-off, and on
    request a duration metric target. Last week, two runs were done (none when quiet)."""
    device = Device()
    goal_id, run_id, once_id, stretch_id = new_id(), new_id(), new_id(), new_id()
    targets: list[dict[str, Any]] = [
        {
            "id": run_id,
            "title": "Easy run",
            "metadata": {
                "goal_id": goal_id,
                "plan_version": 1,
                "kind": "action",
                "rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR",
                "est_minutes": 120,
            },
        },
        {
            "id": once_id,
            "title": "Buy running shoes",
            "metadata": {
                "goal_id": goal_id,
                "plan_version": 1,
                "kind": "once",
                "due_date": LAST_MONDAY.isoformat(),
                "est_minutes": 45,
            },
        },
    ]
    if metric is not None:
        device.add("metrics", metric)
        targets.append(
            {
                "id": stretch_id,
                "title": "Stretch",
                "metadata": {
                    "goal_id": goal_id,
                    "plan_version": 1,
                    "kind": "metric",
                    "metric_id": metric["id"],
                    "target": {"value": 1200, "per": "day", "direction": "at_least"},
                    "est_minutes": 140,
                },
            }
        )
    draft = {
        "goal": {
            "id": goal_id,
            "title": "Run 5 km",
            "area_id": None,
            "metadata": {
                "outcome": "Run 5 km",
                "why": "Hill walks next summer",
                "weeks": 13,
                "weekly_minutes": 300,
            },
        },
        "milestones": [],
        "targets": targets,
        "metrics": [metric] if metric else [],
    }
    built = device.changes(goals.build(draft, status="active"))

    def plan() -> dict[str, Any]:
        return {
            "goal": device.rows[("nodes", goal_id)],
            "milestones": [],
            "targets": [device.rows[("nodes", t["id"])] for t in targets],
            "metrics": [device.rows[("metrics", metric["id"])]] if metric else [],
            "tasks": [r for (table, _), r in device.rows.items() if table == "tasks"],
        }

    started = device.changes(goals.start(plan(), today=STARTED.isoformat(), now=device.stamp()))
    task_id = goals.task_id_for(run_id)
    done = [
        change(
            "events",
            {
                "id": new_id(),
                "ts": f"{day.isoformat()}T18:00:00+00:00",
                "kind": "task_done",
                "task_id": task_id,
                "payload": {"occurrence_date": day.isoformat()},
                "created_at": device.stamp(),
                "updated_at": device.stamp(),
            },
        )
        for day in ([] if quiet else [LAST_MONDAY, LAST_MONDAY + timedelta(days=2)])
    ]
    result = await push(client, *built, *started, *done)
    assert result["rejected"] == [], result
    return {
        "id": goal_id,
        "run": run_id,
        "once": once_id,
        "stretch": stretch_id,
        "device": device,
        "plan": plan,
    }


def note(text: str, next_week: list[dict[str, Any]] | None = None) -> str:
    return json.dumps({"note": text, "next_week": next_week or []})


KIND = note("Two easy runs this week, Monday and Wednesday. That's a good rhythm for week 2.")


async def ask_note(client: AsyncClient, goal_id: str, week: date = LAST_MONDAY) -> dict[str, Any]:
    started = await client.post(
        f"/api/goals/{goal_id}/adjust-note", json={"week_start": week.isoformat()}
    )
    assert started.status_code == 202, started.text
    await run("adjust_note")
    return dict((await client.get(f"/api/goals/adjust-note/{started.json()['job_id']}")).json())


async def ask_lighter(client: AsyncClient, goal_id: str, free: int) -> dict[str, Any]:
    started = await client.post(f"/api/goals/{goal_id}/lighten", json={"free_minutes": free})
    assert started.status_code == 202, started.text
    await run("lighten_week")
    return dict((await client.get(f"/api/goals/lighten/{started.json()['job_id']}")).json())


# ---------------------------------------------------------------- the note


async def test_the_note_narrates_the_weeks_numbers_and_proposes_one_offs(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    old = {
        "id": new_id(),
        "title": "Book a gait check",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }
    await push(auth_client, change("tasks", old))
    goal = await running_goal(auth_client)
    ollama.answers = [
        note(
            "Two easy runs done, Monday and Wednesday.",
            [
                {"title": "Book a gait check", "minutes": 20, "task": "T1"},
                {"title": "Plan a 3 km route", "minutes": 15},
            ],
        )
    ]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done", out
    assert out["note"] == "Two easy runs done, Monday and Wednesday."
    assert out["week_start"] == LAST_MONDAY.isoformat()
    assert out["next_week"] == [
        {"title": "Book a gait check", "minutes": 20, "task_id": old["id"]},
        {"title": "Plan a 3 km route", "minutes": 15, "task_id": None},
    ]
    assert (out["planned_minutes"], out["done_minutes"]) == (165, 80)
    sent = prompt_text(ollama.chats[0])
    assert "Easy run: 2 of 3 done" in sent
    assert "Buy running shoes: not started (a one-off)" in sent
    assert "Week 2 of 13" in sent and "T1: Book a gait check" in sent
    assert ollama.chats[0]["model"] == "test-model"  # the local model: a goal is personal


async def test_an_open_task_named_without_its_label_is_linked(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    old = {
        "id": new_id(),
        "title": "Book a gait check",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }
    await push(auth_client, change("tasks", old))
    goal = await running_goal(auth_client)
    ollama.answers = [note("Two runs done.", [{"title": "Book a gait check", "minutes": 20}])]

    out = await ask_note(auth_client, goal["id"])

    assert out["next_week"] == [{"title": "Book a gait check", "minutes": 20, "task_id": old["id"]}]


async def test_a_guilt_word_in_the_note_is_sent_back_once(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [note("You missed Friday's run, but two got done."), KIND]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done" and out["note"].startswith("Two easy runs")
    assert "leave out the word 'missed'" in prompt_text(ollama.chats[1])


async def test_an_invented_task_label_is_sent_back(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [
        note("Two runs done.", [{"title": "Old thing", "minutes": 10, "task": "T7"}]),
        KIND,
    ]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done" and out["next_week"] == []
    assert "'T7' isn't one of the open tasks" in prompt_text(ollama.chats[1])


async def test_a_one_off_already_in_the_plan_is_not_proposed_again(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [
        note(
            "Two runs done.",
            [
                {"title": "buy  running shoes", "minutes": 45},
                {"title": "Choose running shoes in a shop", "minutes": 45},  # reworded
                {"title": "Map a route", "minutes": 20},
            ],
        )
    ]

    out = await ask_note(auth_client, goal["id"])

    # left out, not sent back: the real model proposes them again when told (D-107)
    assert out["status"] == "done" and len(ollama.chats) == 1
    assert [o["title"] for o in out["next_week"]] == ["Map a route"]


async def test_a_big_one_off_is_left_out(auth_client: AsyncClient, ollama: FakeOllama) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [note("Two runs done.", [{"title": "Run a half marathon", "minutes": 150}])]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done" and out["next_week"] == []


async def test_a_week_with_nothing_done_gets_the_fixed_note(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client, quiet=True)
    step = {"title": "Look up a park route", "minutes": 20}
    ollama.answers = [note("Your weekly runs were completed this week.", [step])]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done"
    first = ollama.chats[0]["messages"][-1]["content"]  # the facts, not the rules
    assert "Planned and done: (not given this week" in first and " of 4" not in first
    assert out["note"] == adjust.QUIET_NOTE and len(ollama.chats) == 1
    assert adjust.guard(out["note"], "note") == out["note"]  # kind by its own rules
    assert [o["title"] for o in out["next_week"]] == ["Look up a park route"]


async def test_counting_what_didnt_happen_is_sent_back(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [note("You ran twice, and 0 of 1 other things."), KIND]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done"
    assert "leave out '0 of'" in prompt_text(ollama.chats[1])


async def test_a_number_not_in_the_week_is_sent_back(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [note("You ran for 2.5 hours this week, toward 5 km."), KIND]

    out = await ask_note(auth_client, goal["id"])

    assert out["status"] == "done"
    retry = prompt_text(ollama.chats[1])
    assert "'2.5' isn't one of this week's numbers" in retry and "'5'" not in retry  # the goal's


async def test_only_a_started_unfinished_goal_on_the_laptop_is_adjusted(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    missing = await auth_client.post(
        f"/api/goals/{new_id()}/adjust-note", json={"week_start": LAST_MONDAY.isoformat()}
    )
    assert missing.status_code == 404
    unstarted = {
        "id": new_id(),
        "type": "goal",
        "title": "Bake bread",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
        "metadata": {"outcome": "Bake bread", "weeks": 8, "weekly_minutes": 120},
    }
    await push(auth_client, change("nodes", unstarted))
    refused = await auth_client.post(
        f"/api/goals/{unstarted['id']}/lighten", json={"free_minutes": 60}
    )
    assert refused.status_code == 409 and "hasn't started" in refused.text


async def test_the_week_asked_for_is_its_monday(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [KIND]

    out = await ask_note(auth_client, goal["id"], week=LAST_MONDAY + timedelta(days=3))

    assert out["week_start"] == LAST_MONDAY.isoformat()


# ---------------------------------------------------------------- the lighter week


def lighten(summary: str, *targets: dict[str, Any]) -> str:
    return json.dumps({"summary": summary, "targets": list(targets)})


async def test_a_lighter_week_fits_the_free_hours_and_remembers_the_full_shape(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    area = await make_area(auth_client)
    tracker = await make_tracker(auth_client, area["id"])
    metric = await make_metric(auth_client, tracker["id"], name="Stretch", type="duration")
    goal = await running_goal(auth_client, metric=metric)
    ollama.answers = [
        lighten(
            "Two runs instead of three, and 10-minute stretches.",
            {"target": "W1", "days": ["MO", "FR"], "minutes_each": 40},
            {"target": "W2", "value": 10, "minutes_a_week": 70},
        )
    ]

    out = await ask_lighter(auth_client, goal["id"], free=180)

    assert out["status"] == "done", out
    assert (out["planned_minutes"], out["lighter_minutes"]) == (260, 150)
    assert out["summary"] == (
        "Easy run: Mon and Fri, 40 min each. Stretch: 10 instead of 20 min a day."
    )
    sent = prompt_text(ollama.chats[0])
    assert (
        "W1 (an action; change with days and minutes_each): Easy run, 40 min each time on "
        "MO WE FR (120 min a week)" in sent
    )
    assert (
        "W2 (a metric target; change with value and minutes_a_week): Stretch, 20 minutes a "
        "day (140 min a week)" in sent
    )
    assert "Free next week for this goal: 180 min" in sent
    run_change, stretch_change = out["targets"]
    assert run_change["id"] == goal["run"]
    assert run_change["metadata"] == {
        "est_minutes": 80,
        "rrule": "FREQ=WEEKLY;BYDAY=MO,FR",
        "target": None,
        "full": {"est_minutes": 120, "rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR", "target": None},
    }
    assert stretch_change["metadata"]["target"]["value"] == 600  # seconds, as stored
    assert stretch_change["metadata"]["full"]["target"]["value"] == 1200

    # Use the lighter week: the device writes the next version; the laptop takes it.
    device: Device = goal["device"]
    edits = [
        {"id": t["id"], "metadata": {k: v for k, v in t["metadata"].items() if v is not None}}
        for t in out["targets"]
    ]
    kept = [*edits, {"id": goal["once"]}]
    adjusted = device.changes(
        goals.adjust(goal["plan"](), kept, today=TODAY.isoformat(), now=device.stamp())
    )
    assert (await push(auth_client, *adjusted))["rejected"] == []
    async with get_sessionmaker()() as session:
        node = await session.get(Node, uuid.UUID(goal["run"]))
        task = await session.get(Task, uuid.UUID(goals.task_id_for(goal["run"])))
        assert node is not None and task is not None
        assert node.metadata_["full"]["rrule"] == "FREQ=WEEKLY;BYDAY=MO,WE,FR"
        assert node.metadata_["plan_version"] == 2
        assert (task.rrule, task.est_minutes) == ("FREQ=WEEKLY;BYDAY=MO,FR", 40)


async def test_a_lighter_week_still_over_is_scaled_to_fit(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal = await running_goal(auth_client)
    ollama.answers = [
        lighten(
            "Three 35-minute runs.",
            {"target": "W1", "days": ["MO", "WE", "FR"], "minutes_each": 35},
        ),
    ]

    out = await ask_lighter(auth_client, goal["id"], free=90)

    # 105 min over 90: the model's shape kept, its sums made to fit here (5-minute steps)
    assert out["status"] == "done" and len(ollama.chats) == 1
    assert out["lighter_minutes"] == 90
    assert out["summary"] == "Easy run: 30 min instead of 40."  # what it became, not 35
    (run,) = out["targets"]
    assert run["metadata"]["rrule"] == "FREQ=WEEKLY;BYDAY=MO,WE,FR"
    assert run["metadata"]["est_minutes"] == 90


def test_a_week_that_cannot_fit_is_refused() -> None:
    node = Node(
        id=uuid.uuid4(),
        title="Easy run",
        type="target",
        metadata_={"kind": "action", "rrule": "FREQ=DAILY", "est_minutes": 140},
    )
    try:  # seven days of at least 5 minutes is 35, more than 20
        adjust.lighter({"W1": adjust.Weekly(node, None)}, [], 20)
    except adjust.Refused as exc:
        assert "even the smallest version comes to 35 min" in str(exc)
    else:
        raise AssertionError("a week that can't fit wasn't refused")


async def test_a_bigger_target_or_unknown_label_is_refused() -> None:
    node = Node(
        id=uuid.uuid4(),
        title="Easy run",
        type="target",
        metadata_={"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=MO", "est_minutes": 30},
    )
    weekly = {"W1": adjust.Weekly(node, None)}
    for out, message in (
        ([{"target": "W9", "days": ["MO"], "minutes_each": 20}], "isn't one of W1"),
        ([{"target": "W1", "days": ["MO", "TU"], "minutes_each": 30}], "more time than now"),
        ([{"target": "W1", "days": ["MO"], "minutes_each": 30}], "isn't lighter"),
        ([{"target": "W1", "value": 3, "minutes_a_week": 10}], "give days and minutes_each"),
    ):
        try:
            adjust.lighter(weekly, out, 60)
        except adjust.Refused as exc:
            assert message in str(exc)
        else:
            raise AssertionError(f"{out} wasn't refused")


def test_a_metric_target_half_given_is_scaled_in_code() -> None:
    metric = Metric(id=uuid.uuid4(), name="Stretching", type="duration")
    node = Node(
        id=uuid.uuid4(),
        title="Stretch",
        type="target",
        metadata_={
            "kind": "metric",
            "est_minutes": 140,
            "target": {"value": 1200, "per": "day", "direction": "at_least"},
        },
    )
    weekly = {"W1": adjust.Weekly(node, metric)}

    by_value, _, after = adjust.lighter(weekly, [{"target": "W1", "value": 10}], 100)
    assert by_value[0]["metadata"]["target"]["value"] == 600 and after == 70

    by_minutes, _, after = adjust.lighter(weekly, [{"target": "W1", "minutes_a_week": 70}], 100)
    assert by_minutes[0]["metadata"]["target"]["value"] == 600 and after == 70

    try:
        adjust.lighter(weekly, [{"target": "W1", "value": 30}], 100)
    except adjust.Refused as exc:
        assert "bigger than now" in str(exc)
    else:
        raise AssertionError("a bigger target wasn't refused")


def test_the_full_shape_is_kept_from_the_first_lighter_week() -> None:
    meta = {
        "kind": "action",
        "rrule": "FREQ=WEEKLY;BYDAY=MO",
        "est_minutes": 30,
        "full": {"rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR", "est_minutes": 90},
    }
    assert adjust.full_shape(meta) == {"rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR", "est_minutes": 90}


def test_the_weeks_lines_say_what_happened_kindly() -> None:
    line = adjust.item_line
    base = {"title": "Easy run", "kind": "action", "things": 3}
    assert line(base | {"things_done": 3}) == "Easy run: all 3 done"
    assert line(base | {"things_done": 0}) == "Easy run: not started this week (3 planned)"
    assert (
        line({"title": "Shoes", "kind": "once", "things": 1, "things_done": 1})
        == "Shoes: done (a one-off)"
    )
    assert date.fromisoformat("2027-01-04") + timedelta(days=7) == adjust.next_monday(
        date(2027, 1, 4)
    )
