"""The goal conversation (P3-04, D-102): one `goal_clarify` job a turn, a draft goal that syncs,
and the checks that keep a turn honest. Ollama is a fake that streams like the OpenAI API."""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import ValidationError

from app.config import LlmRoute, get_settings
from app.db import get_sessionmaker
from app.models import Node, Setting
from app.schemas.goals import GoalMeta
from app.services import jobs as queue
from app.worker.tasks import goal_clarify as task
from app.worker.tasks.goal_clarify import HOURS_REPLIES, OPENER, partial_question, turns_text
from tests.api import make_area, new_id
from tests.test_search import FakeOllama, job, ollama, run
from tests.test_sync import change, push

__all__ = ["ollama"]  # the fixture

T0 = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
GOAL = str(uuid.uuid4())


def turn(asks: str, question: str, answer: str, replies: list[str] | None = None) -> dict[str, Any]:
    return {"question": question, "asks": asks, "replies": replies or [], "answer": answer}


OUTCOME = turn("outcome", OPENER, "Play three songs on guitar for my friends")
HOURS = turn(
    "weekly_hours", "How much time could you give this each week?", "6–8 h", list(HOURS_REPLIES)
)


def model_turn(
    *,
    done: bool = False,
    asks: str | None = None,
    question: str | None = None,
    replies: list[str] | None = None,
    **known: Any,
) -> str:
    fields = {"outcome": None, "why": None, "weeks": None}
    fields |= {"weekly_minutes": None, "week_minutes": None, "area": None}
    return json.dumps(
        {
            "known": fields | known,
            "done": done,
            "asks": asks,
            "question": question,
            "replies": replies or [],
        }
    )


async def ask(client: AsyncClient, turns: list[dict[str, Any]]) -> dict[str, Any]:
    started = await client.post("/api/goals/clarify", json={"goal_id": GOAL, "turns": turns})
    assert started.status_code == 202, started.text
    await run("goal_clarify")
    response = await client.get(f"/api/goals/clarify/{started.json()['job_id']}")
    return dict(response.json())


async def set_week_total(minutes: int) -> None:
    async with get_sessionmaker()() as session, session.begin():
        session.add(Setting(key="goal_week_minutes", value=minutes))


# ---------------------------------------------------------------- turns


async def test_the_first_question_needs_no_model(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    out = await ask(auth_client, [])

    assert out["status"] == "done" and out["done"] is False
    assert out["turn"] == {"question": OPENER, "asks": "outcome", "replies": []}
    assert ollama.chats == []


async def test_a_question_streams_then_a_checked_turn_is_kept(
    auth_client: AsyncClient, ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    await make_area(auth_client, name="Music")
    ollama.answers = [
        model_turn(
            asks="timeframe",
            question="By when would you love to play them?",
            replies=["In 3 months", "By summer"],
            outcome="Play three songs for friends",
            area="music",
        )
    ]
    monkeypatch.setattr(task, "SAVE_EVERY_SECONDS", 0.0)
    partials: list[str] = []
    report = queue.report

    async def spy(session: Any, job_id: uuid.UUID, attempts: int, output: dict[str, Any]) -> bool:
        if output.get("partial"):
            partials.append(output["turn"]["question"])
        return await report(session, job_id, attempts, output)

    monkeypatch.setattr(queue, "report", spy)

    out = await ask(auth_client, [OUTCOME])

    assert out["done"] is False and out["partial"] is False
    assert out["turn"] == {
        "question": "By when would you love to play them?",
        "asks": "timeframe",
        "replies": ["In 3 months", "By summer"],
    }
    assert out["known"]["outcome"] == "Play three songs for friends"
    assert out["known"]["area_id"] is not None  # matched to their own area
    assert len(partials) > 2 and partials == sorted(partials, key=len)  # it grew
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "Their areas: Music" in prompt
    assert f"Q1 (outcome): {OPENER}\nA1: Play three songs" in prompt
    assert "not known yet: ask it once" in prompt  # the week total hasn't been asked
    assert ollama.chats[0]["response_format"]["type"] == "json_schema"
    finished = await job(out["job_id"])
    assert (finished.prompt_name, finished.prompt_version) == ("goal_clarify", "v1")


async def test_the_weekly_hours_question_offers_the_three_replies(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [
        model_turn(
            asks="weekly_hours", question="How many hours a week feel doable?", replies=["Lots"]
        )
    ]

    out = await ask(auth_client, [OUTCOME])

    assert out["turn"]["replies"] == ["3–5 h", "6–8 h", "10 or more"]


async def test_a_tapped_hours_reply_sets_the_minutes_not_the_model(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [
        model_turn(
            asks="why", question="What makes this matter to you?", weekly_minutes=480, outcome="x"
        )
    ]

    out = await ask(auth_client, [OUTCOME, HOURS])

    assert out["known"]["weekly_minutes"] == 420  # "6–8 h"


async def test_asking_again_for_something_told_is_retried(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [
        model_turn(asks="weekly_hours", question="How much time a week can you give?"),
        model_turn(asks="why", question="What makes this matter to you?"),
    ]

    out = await ask(auth_client, [OUTCOME, HOURS])

    assert out["turn"]["asks"] == "why"
    assert "already asked about the weekly hours" in ollama.chats[1]["messages"][1]["content"]


async def test_a_skipped_question_isnt_asked_again(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    skipped_why = turn("why", "What makes this matter to you?", "")
    ollama.answers = [
        model_turn(asks="why", question="Why does it matter?"),
        model_turn(asks="timeframe", question="By when would you love this?"),
    ]

    out = await ask(auth_client, [OUTCOME, skipped_why])

    assert out["turn"]["asks"] == "timeframe"
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "Already asked (never again): outcome, why" in prompt
    assert "Not asked yet: timeframe, weekly_hours, week_total" in prompt


async def test_on_the_last_try_the_next_needed_question_is_asked_for_it(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    again = model_turn(asks="weekly_hours", question="How many hours could you give?")
    ollama.answers = [again, again]

    out = await ask(auth_client, [OUTCOME, HOURS])

    assert out["status"] == "done" and out["done"] is False  # never parked
    assert out["turn"] == {
        "question": "By when would you like this to be true?",
        "asks": "timeframe",
        "replies": ["In 3 months", "In 6 months", "In a year"],
    }


async def test_done_too_soon_asks_what_a_goal_still_needs(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    await set_week_total(600)
    ollama.answers = [model_turn(done=True, outcome="Run 5 km", weeks=8)]

    out = await ask(auth_client, [OUTCOME])

    assert out["done"] is False
    assert out["turn"]["asks"] == "weekly_hours"
    assert out["turn"]["replies"] == ["3–5 h", "6–8 h", "10 or more"]


async def test_a_week_total_nobody_asked_for_is_dropped(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [model_turn(done=True, outcome="x", weeks=13, week_minutes=7200)]

    out = await ask(auth_client, [OUTCOME, HOURS])

    assert out["known"]["week_minutes"] is None


async def test_a_tapped_week_total_sets_the_minutes(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    total = turn("week_total", "How many hours for all your goals?", "15 or more")
    ollama.answers = [model_turn(done=True, outcome="x", weeks=13, week_minutes=60)]

    out = await ask(auth_client, [OUTCOME, HOURS, total])

    assert (out["known"]["weekly_minutes"], out["known"]["week_minutes"]) == (420, 900)


async def test_a_question_about_something_it_already_knows_is_retried(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [
        model_turn(asks="timeframe", question="By when?", weeks=13),
        model_turn(asks="why", question="Why does this matter?", weeks=13),
    ]

    out = await ask(auth_client, [OUTCOME])

    assert out["turn"]["asks"] == "why"


async def test_the_week_total_is_asked_only_while_unknown(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    await set_week_total(600)
    ollama.answers = [
        model_turn(asks="week_total", question="How many hours a week for all your goals?"),
        model_turn(done=True, outcome="Play three songs", weeks=13, weekly_minutes=420),
    ]

    out = await ask(auth_client, [OUTCOME, HOURS])

    assert out["done"] is True
    assert "10 h (already known: never ask it)" in ollama.chats[0]["messages"][1]["content"]
    assert "already known" in ollama.chats[1]["messages"][1]["content"]


async def test_done_when_it_knows_enough(auth_client: AsyncClient, ollama: FakeOllama) -> None:
    ollama.answers = [
        model_turn(
            done=True,
            outcome="Play three songs",
            why="To play for friends",
            weeks=13,
            weekly_minutes=420,
            week_minutes=600,
        )
    ]

    total = turn("week_total", "How many hours for all your goals?", "About ten")
    out = await ask(auth_client, [OUTCOME, HOURS, total])

    assert out["done"] is True and out["turn"] is None and out["assumed"] == []
    assert out["known"] | {"area_id": None} == {
        "outcome": "Play three songs",
        "why": "To play for friends",
        "weeks": 13,
        "weekly_minutes": 420,
        "week_minutes": 600,
        "area_id": None,
    }


async def test_after_six_questions_it_stops_and_fills_defaults(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    skipped = [turn("why", "What makes this matter to you?", "")] * 4
    ollama.answers = [model_turn(asks="timeframe", question="By when?")]  # it would go on

    out = await ask(auth_client, [OUTCOME, *skipped, turn("timeframe", "By when?", "")])

    assert out["done"] is True and out["turn"] is None
    assert out["known"]["outcome"] == "Play three songs on guitar for my friends"  # their words
    assert (out["known"]["weeks"], out["known"]["weekly_minutes"]) == (13, 240)
    assert out["assumed"] == ["outcome", "weeks", "weekly_minutes"]
    assert "Questions left: none" in ollama.chats[0]["messages"][1]["content"]


async def test_a_goal_stays_on_the_laptop_even_when_the_task_is_routed_out(
    auth_client: AsyncClient, ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_EXTERNAL_BASE_URL", "https://api.example.com/v1")
    monkeypatch.setenv("LLM_EXTERNAL_API_KEY", "sk-test")
    monkeypatch.setenv(
        "LLM_ROUTES",
        '{"goal_clarify": ' + LlmRoute(provider="external", model="big").model_dump_json() + "}",
    )
    get_settings.cache_clear()
    ollama.answers = [model_turn(asks="why", question="What makes this matter to you?")]

    out = await ask(auth_client, [OUTCOME])

    assert out["turn"]["asks"] == "why"
    assert ollama.chats[0]["model"] == "test-model"  # the local model, on this laptop


@pytest.mark.parametrize(
    "turns",
    [
        [OUTCOME | {"answer": None}],  # not answered yet
        [OUTCOME] * 7,  # more than 6 questions
        [OUTCOME | {"asks": "budget"}],
        [OUTCOME | {"replies": ["a", "b", "c", "d", "e"]}],
    ],
)
async def test_the_request_is_checked(
    auth_client: AsyncClient, turns: list[dict[str, Any]]
) -> None:
    response = await auth_client.post("/api/goals/clarify", json={"goal_id": GOAL, "turns": turns})

    assert response.status_code == 422


# ---------------------------------------------------------------- the parts


def test_the_question_shows_while_the_json_streams() -> None:
    raw = '{"known": {"outcome": null}, "done": false, "asks": "why", "question": "What ma'
    assert partial_question(raw) == "What ma"
    assert (
        partial_question(raw + 'kes \\"this\\" matter?", "replies"') == 'What makes "this" matter?'
    )
    assert partial_question('{"question": "A\\') == "A"
    assert partial_question('{"known": {') == ""


def test_skipped_answers_are_marked() -> None:
    text = turns_text([OUTCOME, turn("why", "Why?", "")])
    assert text.endswith("Q2 (why): Why?\nA2: (skipped)")


# ---------------------------------------------------------------- the draft goal


def draft_row(**metadata: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "type": "goal",
        "title": "New goal",
        "created_at": T0.isoformat(),
        "updated_at": T0.isoformat(),
        "metadata": {"draft": True} | metadata,
    }


async def test_a_draft_goal_and_its_conversation_sync(auth_client: AsyncClient) -> None:
    row = draft_row(clarify={"turns": [OUTCOME, HOURS | {"answer": None}], "done": False})

    result = await push(auth_client, change("nodes", row))

    assert result["rejected"] == []
    async with get_sessionmaker()() as session:
        node = await session.get(Node, uuid.UUID(row["id"]))
        assert node is not None
        assert node.metadata_["clarify"]["turns"][1]["asks"] == "weekly_hours"


async def test_a_draft_goal_cant_have_started(auth_client: AsyncClient) -> None:
    result = await push(auth_client, change("nodes", draft_row(starts_on="2026-12-21")))

    assert result["accepted"] == []
    assert "a draft goal hasn't started" in result["rejected"][0]["reason"]


async def test_a_goal_that_isnt_a_draft_is_whole(auth_client: AsyncClient) -> None:
    result = await push(auth_client, change("nodes", draft_row(draft=False, outcome="Run")))

    assert result["accepted"] == []
    assert "outcome, weeks and weekly_minutes" in result["rejected"][0]["reason"]


def test_a_draft_needs_nothing_but_can_hold_a_conversation() -> None:
    assert GoalMeta.model_validate({"draft": True}).outcome is None
    with pytest.raises(ValidationError):
        GoalMeta.model_validate({"draft": True, "clarify": {"turns": [OUTCOME] * 7}})


async def test_a_draft_goals_numbers(auth_client: AsyncClient) -> None:
    row = draft_row()
    await push(auth_client, change("nodes", row))

    response = await auth_client.get(f"/api/goals/{row['id']}/fit")

    assert response.status_code == 200
    body = response.json()
    assert body["fit"]["goal_minutes"] == 0 and body["week"]["line"] is None
