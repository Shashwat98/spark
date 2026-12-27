"""A goal's plan proposal (P3-05, D-103): the `plan_goal` job, its checks, the fit retry, and
Trim it. Ollama is the streaming fake from test_search."""

import json
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.db import get_sessionmaker
from app.models import Edge, Node, Task
from app.services import goal_proposals as proposals
from app.services import goals
from app.worker.tasks.plan_goal import PlanOut
from tests.api import make_area, make_metric, make_tracker, new_id
from tests.test_pipeline import FakeOllama, ollama
from tests.test_search import job, run
from tests.test_sync import change, push

__all__ = ["ollama"]  # the fixture

T0 = datetime.now(UTC) - timedelta(days=1)  # in the past, so sync never clamps it


def goal_row(**metadata: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "type": "goal",
        "title": "Play three songs",
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
        "metadata": {"outcome": "Play three songs", "weeks": 13, "weekly_minutes": 240} | metadata,
    }


def task_row(title: str, **fields: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "title": title,
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
    } | fields


def action(title: str, days: list[str], minutes: int) -> dict[str, Any]:
    """`minutes` a week, spread over the days (the model gives each time)."""
    assert minutes % len(days) == 0
    return {"title": title, "days": days, "minutes_each": minutes // len(days)}


def metric_target(
    title: str, label: str, value: float, minutes: int, **more: Any
) -> dict[str, Any]:
    return {
        "title": title,
        "metric": label,
        "value": value,
        "per": "week",
        "direction": "at_least",
        "minutes_a_week": minutes,
    } | more


def plan(
    weekly: list[dict[str, Any]],
    first_week: list[dict[str, Any]] | None = None,
    milestones: int = 3,
) -> str:
    return json.dumps(
        {
            "milestones": [{"title": f"Step {n + 1} done"} for n in range(milestones)],
            "actions": [w for w in weekly if "metric" not in w],
            "metric_targets": [w for w in weekly if "metric" in w],
            "first_week": first_week or [],
        }
    )


SMALL = plan([action("Practise chords", ["MO", "WE", "FR"], 90)])


async def setup_goal(client: AsyncClient, **metadata: Any) -> str:
    row = goal_row(**metadata)
    result = await push(client, change("nodes", row))
    assert result["rejected"] == [], result
    return str(row["id"])


async def ask(client: AsyncClient, goal_id: str, *, trim: bool = False) -> dict[str, Any]:
    started = await client.post(f"/api/goals/{goal_id}/plan", json={"trim": trim})
    assert started.status_code == 202, started.text
    await run("plan_goal")
    response = await client.get(f"/api/goals/plan/{started.json()['job_id']}")
    return dict(response.json())


async def plan_of(goal_id: str) -> tuple[Node, list[Node]]:
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, uuid.UUID(goal_id))
        assert goal is not None
        rows = await session.scalars(
            select(Node)
            .where(Node.metadata_["goal_id"].astext == goal_id)
            .order_by(Node.created_at, Node.id)
        )
        return goal, list(rows)


def prompt_text(chat: dict[str, Any]) -> str:
    return "\n".join(m["content"] for m in chat["messages"])


# ---------------------------------------------------------------- a proposal


async def test_a_plan_is_proposed_as_suggested_nodes(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    area = await make_area(auth_client, name="Music")
    tracker = await make_tracker(auth_client, area["id"], name="Guitar")
    metric = await make_metric(
        auth_client, tracker["id"], name="Songs", type="number", unit="songs"
    )
    task = task_row("Restring the guitar")
    await push(auth_client, change("tasks", task))
    goal_id = await setup_goal(auth_client)
    ollama.answers = [
        plan(
            [
                action("Practise chords", ["FR", "MO", "WE"], 90),
                metric_target("Learn songs", "M1", 1, 60),
            ],
            [
                {"title": "Restring it", "minutes": 20, "task": "T1"},
                {"title": "Pick songs", "minutes": 15},
            ],
        )
    ]

    out = await ask(auth_client, goal_id)

    assert out["status"] == "done", out
    assert out["planned_minutes"] == 150 and out["weekly_minutes"] == 240
    assert out["over_budget"] is False and out["trimmed"] is False
    sent = prompt_text(ollama.chats[0])
    assert "T1: Restring the guitar" in sent and "M1: Guitar › Songs (songs)" in sent
    assert ollama.chats[0]["model"] == "test-model"  # the local model: a goal is personal
    goal, nodes = await plan_of(goal_id)
    assert {n.status for n in nodes} == {"suggested"}
    milestones = sorted(
        (n for n in nodes if n.type == "milestone"), key=lambda n: n.metadata_["period_start"]
    )
    assert len(milestones) == 3
    today = date.fromisoformat(milestones[0].metadata_["period_start"])
    assert milestones[-1].metadata_["period_end"] == (today + timedelta(days=90)).isoformat()
    targets = {n.title: n.metadata_ for n in nodes if n.type == "target"}
    assert targets["Practise chords"]["rrule"] == "FREQ=WEEKLY;BYDAY=MO,WE,FR"
    assert targets["Learn songs"]["metric_id"] == metric["id"]
    assert targets["Restring the guitar"]["task_id"] == task["id"]  # linked: its own name
    assert targets["Pick songs"]["kind"] == "once"
    async with get_sessionmaker()() as session:
        edges = (await session.scalars(select(Edge).where(Edge.dst == goal.id))).all()
    assert len(edges) == len(nodes) and {e.type for e in edges} == {"part_of"}
    assert goal.metadata_["proposal"]["planned_minutes"] == 150
    assert goal.status == "active" and goal.updated_at == T0  # still the person's goal


async def test_the_proposal_reaches_the_device_and_can_start_there(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client)
    ollama.answers = [SMALL]
    await ask(auth_client, goal_id)
    goal, nodes = await plan_of(goal_id)
    rows = [
        {"id": str(n.id), "title": n.title, "status": n.status, "metadata": n.metadata_}
        for n in nodes
    ]
    started = goals.start(
        {
            "goal": {"id": goal_id, "title": goal.title, "metadata": goal.metadata_},
            "milestones": [r for r, n in zip(rows, nodes, strict=True) if n.type == "milestone"],
            "targets": [r for r, n in zip(rows, nodes, strict=True) if n.type == "target"],
        },
        today=date.today().isoformat(),
        now=datetime.now(UTC).isoformat(),
    )
    assert any(op["table"] == "tasks" and op["create"] for op in started)


async def test_an_open_task_named_without_its_label_is_linked(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    task = task_row("Restring the guitar")
    await push(auth_client, change("tasks", task))
    goal_id = await setup_goal(auth_client)
    steps = [{"title": t, "minutes": 20} for t in ("Restring guitar", "Tune the guitar")]
    ollama.answers = [plan([action("Practise chords", ["MO"], 60)], steps)]

    await ask(auth_client, goal_id)

    _, nodes = await plan_of(goal_id)
    once = {n.title: n.metadata_.get("task_id") for n in nodes if n.metadata_.get("kind") == "once"}
    assert once == {"Restring the guitar": task["id"], "Tune the guitar": None}


def test_a_step_is_an_open_task_only_when_it_nearly_says_so() -> None:
    tasks = {
        "T1": Task(title="Book dentist appointment"),
        "T2": Task(title="Email supervisor about chapter 2"),
        "T3": Task(title="Draft cover letter for ML role"),
    }
    assert proposals.task_named("Book a dentist appointment", tasks) == "T1"
    assert proposals.task_named("Draft cover letter", tasks) == "T3"
    assert proposals.task_named("Book doctor appointment", tasks) is None
    assert proposals.task_named("Email supervisor about chapter 3", tasks) is None


async def test_an_invented_label_is_sent_back_once(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client)
    invented = plan(
        [action("Practise", ["MO"], 60)], [{"title": "Old task", "minutes": 10, "task": "T9"}]
    )
    ollama.answers = [invented, SMALL]

    out = await ask(auth_client, goal_id)

    assert out["status"] == "done" and len(ollama.chats) == 2
    assert "'T9' isn't one of the open tasks" in prompt_text(ollama.chats[1])
    _, nodes = await plan_of(goal_id)
    assert all(n.metadata_.get("task_id") is None for n in nodes)


async def test_an_invented_metric_twice_parks_the_job(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client)
    wrong = plan([metric_target("Run", "M4", 5, 60)])
    ollama.answers = [wrong, wrong]

    out = await ask(auth_client, goal_id)

    assert out["status"] == "parked" and "'M4' isn't one of the metrics" in out["error"]
    _, nodes = await plan_of(goal_id)
    assert nodes == []  # nothing invented survives


async def test_a_duration_target_is_kept_in_seconds(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    area = await make_area(auth_client, name="Health")
    tracker = await make_tracker(auth_client, area["id"], name="Sleep")
    await make_metric(auth_client, tracker["id"], name="Sleep", type="duration")
    goal_id = await setup_goal(auth_client)
    ollama.answers = [plan([metric_target("Sleep more", "M1", 450, 0, per="day")])]

    await ask(auth_client, goal_id)

    assert "M1: Sleep (minutes)" in prompt_text(ollama.chats[0])
    _, nodes = await plan_of(goal_id)
    target = next(n for n in nodes if n.type == "target")
    assert target.metadata_["target"] == {"value": 27000, "per": "day", "direction": "at_least"}


async def test_a_goal_is_offered_its_own_areas_metrics(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    music = await make_area(auth_client, name="Music")
    health = await make_area(auth_client, name="Health")
    guitar = await make_tracker(auth_client, music["id"], name="Guitar")
    sleep = await make_tracker(auth_client, health["id"], name="Sleep")
    await make_metric(auth_client, guitar["id"], name="Practice")
    await make_metric(auth_client, sleep["id"], name="Sleep")
    in_music = goal_row()
    in_music["area_id"] = music["id"]
    await push(auth_client, change("nodes", in_music))
    anywhere = await setup_goal(auth_client)
    ollama.answers = [SMALL, SMALL]

    await ask(auth_client, str(in_music["id"]))
    await ask(auth_client, anywhere)

    assert "Guitar › Practice" in prompt_text(ollama.chats[0])
    assert "Sleep" not in prompt_text(ollama.chats[0])
    assert "Sleep (minutes)" in prompt_text(ollama.chats[1])  # no area: all of them


async def test_a_duration_in_the_wrong_unit_is_sent_back(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    area = await make_area(auth_client, name="Music")
    tracker = await make_tracker(auth_client, area["id"], name="Guitar")
    await make_metric(auth_client, tracker["id"], name="Practice", type="duration")
    goal_id = await setup_goal(auth_client)
    seconds = plan([metric_target("Practise", "M1", 7200, 120)])  # 2 h a week, in seconds
    minutes = plan([metric_target("Practise", "M1", 120, 120)])
    ollama.answers = [seconds, minutes]

    out = await ask(auth_client, goal_id)

    assert out["status"] == "done" and len(ollama.chats) == 2
    assert "a duration's value is in minutes" in prompt_text(ollama.chats[1])
    _, nodes = await plan_of(goal_id)
    assert next(n for n in nodes if n.type == "target").metadata_["target"]["value"] == 7200


# ---------------------------------------------------------------- fit


async def test_a_plan_well_over_the_goals_hours_is_trimmed_once(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client, weekly_minutes=120)
    ollama.answers = [
        plan([action("Practise", ["MO", "TU", "WE", "TH", "FR"], 300)]),
        plan([action("Practise", ["MO", "WE", "FR"], 120)]),
    ]

    out = await ask(auth_client, goal_id)

    assert out["planned_minutes"] == 120 and out["trimmed"] is True
    assert out["over_budget"] is False
    assert "Budget: (none)" in prompt_text(ollama.chats[0])
    assert "fit everything in 2 h a week or less" in prompt_text(ollama.chats[1])
    _, nodes = await plan_of(goal_id)
    assert [n.metadata_["est_minutes"] for n in nodes if n.type == "target"] == [120]


async def test_still_over_after_the_retry_is_kept_lighter_and_marked(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client, weekly_minutes=120)
    ollama.answers = [
        plan([action("Practise", ["MO", "WE", "FR"], 300)]),
        plan([action("Practise", ["MO", "WE"], 200)]),
    ]

    out = await ask(auth_client, goal_id)

    assert len(ollama.chats) == 2  # one retry, never more
    assert out["planned_minutes"] == 200 and out["over_budget"] is True
    goal, _ = await plan_of(goal_id)
    assert goal.metadata_["proposal"]["over_budget"] is True


async def test_a_little_over_isnt_retried(auth_client: AsyncClient, ollama: FakeOllama) -> None:
    goal_id = await setup_goal(auth_client, weekly_minutes=120)
    ollama.answers = [plan([action("Practise", ["MO", "WE"], 130)])]  # within 10%

    out = await ask(auth_client, goal_id)

    assert len(ollama.chats) == 1
    assert out["over_budget"] is True and out["trimmed"] is False  # Trim it is offered


async def test_a_limit_carries_no_hours(auth_client: AsyncClient, ollama: FakeOllama) -> None:
    area = await make_area(auth_client, name="Health")
    tracker = await make_tracker(auth_client, area["id"], name="Screen")
    await make_metric(auth_client, tracker["id"], name="Phone", type="duration")
    goal_id = await setup_goal(auth_client, weekly_minutes=60)
    limit = metric_target("Less phone", "M1", 60, 600, per="day", direction="at_most")
    ollama.answers = [plan([action("Read", ["MO"], 60), limit])]

    out = await ask(auth_client, goal_id)

    assert out["planned_minutes"] == 60 and len(ollama.chats) == 1


# ---------------------------------------------------------------- Trim it


async def test_trim_sees_the_persons_edits_and_replaces_the_proposal(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client, weekly_minutes=120)
    ollama.answers = [plan([action("Practise", ["MO", "WE"], 130)])]
    await ask(auth_client, goal_id)
    _, before = await plan_of(goal_id)
    target = next(n for n in before if n.type == "target")
    edited = {
        "id": str(target.id),
        "type": "target",
        "title": "Practise the hard bits",
        "status": "suggested",  # an edit keeps it a proposal
        "created_at": target.created_at.isoformat(),
        "updated_at": datetime.now(UTC).isoformat(),
        "metadata": target.metadata_ | {"est_minutes": 180},
    }
    assert (await push(auth_client, change("nodes", edited)))["rejected"] == []
    ollama.answers = [plan([action("Practise the hard bits", ["MO", "WE"], 100)])]

    out = await ask(auth_client, goal_id, trim=True)

    sent = prompt_text(ollama.chats[1])
    assert "Practise the hard bits: 90 min each time, on MO,WE" in sent
    assert "fit everything in 2 h a week or less" in sent
    assert out["planned_minutes"] == 100 and out["over_budget"] is False
    goal, after = await plan_of(goal_id)
    live = [n for n in after if n.status != "archived"]
    assert {n.id for n in before} == {n.id for n in after if n.status == "archived"}
    assert [n.metadata_["est_minutes"] for n in live if n.type == "target"] == [100]
    assert goal.metadata_["proposal"]["trim"] is True


async def test_change_sends_what_they_said_with_the_plan_as_it_stands(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client)
    ollama.answers = [SMALL, plan([action("Practise chords", ["MO", "WE"], 90)])]
    await ask(auth_client, goal_id)

    started = await auth_client.post(
        f"/api/goals/{goal_id}/plan", json={"note": "  No Fridays, I work late  "}
    )
    await run("plan_goal")

    assert started.status_code == 202
    assert "(nothing: this is their first look)" in prompt_text(ollama.chats[0])
    sent = prompt_text(ollama.chats[1])
    assert "What they'd like changed: No Fridays, I work late" in sent
    assert "Practise chords: 30 min each time, on MO,WE,FR" in sent
    assert "Budget: (none)" in sent  # a change isn't a trim
    goal, nodes = await plan_of(goal_id)
    live = [n for n in nodes if n.status == "suggested" and n.type == "target"]
    assert [n.metadata_["rrule"] for n in live] == ["FREQ=WEEKLY;BYDAY=MO,WE"]
    assert goal.metadata_["proposal"]["note"] == "No Fridays, I work late"


# ---------------------------------------------------------------- asking


async def test_only_a_whole_unstarted_goal_on_the_laptop_gets_a_plan(
    auth_client: AsyncClient,
) -> None:
    missing = await auth_client.post(f"/api/goals/{new_id()}/plan", json={})
    assert missing.status_code == 404 and "sync" in missing.json()["detail"]

    draft = goal_row(draft=True)
    await push(auth_client, change("nodes", draft))
    talking = await auth_client.post(f"/api/goals/{draft['id']}/plan", json={})
    assert talking.status_code == 409

    started = await setup_goal(auth_client, starts_on="2026-12-01")
    running = await auth_client.post(f"/api/goals/{started}/plan", json={})
    assert running.status_code == 409 and "already started" in running.json()["detail"]


async def test_other_goals_are_context_but_private_ones_arent(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    shown = goal_row(starts_on="2026-12-01", outcome="Read more")
    shown["title"] = "Read more"
    hidden = goal_row(starts_on="2026-12-01", outcome="Something personal")
    hidden |= {"title": "Something personal", "private": True}
    await push(auth_client, change("nodes", shown), change("nodes", hidden))
    goal_id = await setup_goal(auth_client)
    ollama.answers = [SMALL]

    await ask(auth_client, goal_id)

    sent = prompt_text(ollama.chats[0])
    assert "Read more: 4 h a week given" in sent
    assert "Something personal" not in sent


async def test_a_started_goal_is_left_alone_by_a_queued_job(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    goal_id = await setup_goal(auth_client)
    started = await auth_client.post(f"/api/goals/{goal_id}/plan", json={})
    async with get_sessionmaker()() as session, session.begin():
        goal = await session.get(Node, uuid.UUID(goal_id))
        assert goal is not None
        goal.metadata_ = goal.metadata_ | {"starts_on": "2026-12-21"}

    await run("plan_goal")

    found = await job(started.json()["job_id"])
    assert found.output == {"skipped": "started"} and ollama.chats == []


# ---------------------------------------------------------------- pieces


def test_days_become_a_repeat_rule() -> None:
    assert proposals.rule_for(["FR", "MO"]) == "FREQ=WEEKLY;BYDAY=MO,FR"
    assert proposals.rule_for(["MO", "TU", "WE", "TH", "FR", "SA", "SU"]) == "FREQ=DAILY"


def test_milestones_split_the_timeframe() -> None:
    parts = proposals.periods(date(2026, 1, 1), 4, 2)
    assert parts == [
        (date(2026, 1, 1), date(2026, 1, 14)),
        (date(2026, 1, 15), date(2026, 1, 28)),
    ]


@pytest.mark.parametrize(
    ("actions", "metric_targets"),
    [
        ([], []),  # nothing weekly
        ([{"title": "Run", "days": [], "minutes_each": 20}], []),
        ([{"title": "Run", "days": ["MO", "MO"], "minutes_each": 20}], []),
        ([], [{"title": "Run", "metric": "M1", "value": 5, "minutes_a_week": 60}]),  # no per
    ],
)
def test_a_plan_must_have_every_field(
    actions: list[dict[str, Any]], metric_targets: list[dict[str, Any]]
) -> None:
    with pytest.raises(ValueError):
        PlanOut.model_validate(
            {
                "milestones": [{"title": "One"}, {"title": "Two"}],
                "actions": actions,
                "metric_targets": metric_targets,
                "first_week": [],
            }
        )


def test_a_label_copied_into_a_title_is_dropped() -> None:
    assert proposals.clean_title("M1: Running › Distance") == "Running › Distance"
    assert proposals.clean_title("T3 - Draft cover letter") == "Draft cover letter"
    assert proposals.clean_title("Read M1 pages") == "Read M1 pages"
