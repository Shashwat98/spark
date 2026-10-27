"""Think with me (P2-19, D-085). Ollama is a fake that streams like the OpenAI API."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import ValidationError

from app.config import LlmRoute, get_settings
from app.services import jobs as queue
from app.worker.tasks import think_question as think_module
from app.worker.tasks.think_question import OPENER, ThinkQuestion, latest, turns_text
from tests.test_search import FakeOllama, job, ollama, run

__all__ = ["ollama"]  # the fixture

ENTRY = "Rain all evening. I read about solar sails again."


async def ask(client: AsyncClient, **body: Any) -> dict[str, Any]:
    started = await client.post("/api/journal/think", json={"entry_id": str(uuid.uuid4())} | body)
    assert started.status_code == 202, started.text
    await run("think_question")
    response = await client.get(f"/api/journal/think/{started.json()['job_id']}")
    return dict(response.json())


async def test_the_question_streams_then_a_validated_one_is_kept(
    auth_client: AsyncClient, ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    ollama.answers = ['"What drew you back to solar sails tonight?"']
    monkeypatch.setattr(think_module, "SAVE_EVERY_SECONDS", 0.0)
    partials: list[str] = []
    report = queue.report

    async def spy(session: Any, job_id: uuid.UUID, attempts: int, output: dict[str, Any]) -> bool:
        partials.append(output["question"])
        return await report(session, job_id, attempts, output)

    monkeypatch.setattr(queue, "report", spy)

    out = await ask(
        auth_client,
        entry=ENTRY,
        turns=[{"question": "How did the evening feel?", "answer": "Quiet."}],
    )

    assert out["status"] == "done" and out["partial"] is False
    assert out["question"] == "What drew you back to solar sails tonight?"  # quotes dropped
    assert len(partials) > 2 and partials == sorted(partials, key=len)  # it grew
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert ENTRY in prompt
    assert "Q: How did the evening feel?\nA: Quiet." in prompt
    finished = await job(out["job_id"])
    assert (finished.prompt_name, finished.prompt_version) == ("think_question", "v1")


async def test_more_than_one_question_is_retried_and_never_kept(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = ["Why? And what next?", "What would you try first?"]

    out = await ask(auth_client, entry=ENTRY)

    assert out["question"] == "What would you try first?"
    assert "exactly one question" in ollama.chats[1]["messages"][1]["content"]


async def test_an_empty_entry_gets_the_opener_without_the_model(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    out = await ask(auth_client, entry="  ")

    assert (out["status"], out["question"]) == ("done", OPENER)
    assert ollama.chats == []


async def test_a_journal_entry_stays_on_the_laptop_even_when_the_task_is_routed_out(
    auth_client: AsyncClient, ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_EXTERNAL_BASE_URL", "https://api.example.com/v1")
    monkeypatch.setenv("LLM_EXTERNAL_API_KEY", "sk-test")
    monkeypatch.setenv(
        "LLM_ROUTES",
        '{"think_question": ' + LlmRoute(provider="external", model="big").model_dump_json() + "}",
    )
    get_settings.cache_clear()
    ollama.answers = ["What mattered most?"]

    out = await ask(auth_client, entry=ENTRY)

    assert out["question"] == "What mattered most?"
    assert ollama.chats[0]["model"] == "test-model"  # the local model, on this laptop
    assert (await job(out["job_id"])).model == "test-model"


def test_a_question_is_tidied_and_checked() -> None:
    assert ThinkQuestion(question="Question: what  helped?").question == "what helped?"
    assert ThinkQuestion(question="*What changed?*").question == "What changed?"
    for bad in ["Tell me more.", "Why? How?", "?"]:
        with pytest.raises(ValidationError):
            ThinkQuestion(question=bad)


def test_only_the_latest_part_of_a_long_entry_is_sent() -> None:
    long = "First thoughts. " * 300 + "\nThe last line."
    sent = latest(long, limit=400)
    assert sent.startswith("…") and sent.endswith("The last line.")
    assert len(sent) <= 401
    assert latest("Short.") == "Short."


def test_skipped_questions_are_marked() -> None:
    assert turns_text([]) == "None yet: this is the first question."
    assert turns_text([{"question": "Why?", "answer": ""}]) == "Q: Why?\nA: (skipped)"


async def test_the_request_is_checked(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/journal/think",
        json={"entry_id": str(uuid.uuid4()), "turns": [{"question": "", "answer": "x"}]},
    )
    assert response.status_code == 422
