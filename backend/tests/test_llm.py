"""The LLM layer (P2-04): routing and the private guard, prompts, structured output.

No test talks to a real model: requests go to a mock transport (no LLM calls in CI).
`scripts/llm_smoke.py` runs the same path against the laptop's Ollama.
"""

import ast
import hashlib
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx2  # openai 3.x's HTTP library; its MockTransport stands in for Ollama
import pytest
from pydantic import SecretStr
from sqlalchemy import update

from app.config import LlmRoute, Settings, get_settings
from app.db import get_sessionmaker
from app.llm import client
from app.llm.prompts import PROMPTS_DIR, PromptError, load, parse, versions
from app.llm.router import LlmNotConfigured, PrivateRoutingError, Route, check_route, route
from app.models import Job
from app.services import jobs as queue
from app.services.jobs import JobSpec
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker

APP_DIR = Path(__file__).resolve().parents[1] / "app"
EXTERNAL = "https://api.example.com/v1"


def settings(**fields: Any) -> Settings:
    values = {"database_url": "postgresql+asyncpg://unused/unused", "llm_model": "local-model"}
    return Settings(_env_file=None, **(values | fields))


def external_settings(**fields: Any) -> Settings:
    return settings(
        llm_routes={"link_judge": LlmRoute(provider="external", model="big-model")},
        llm_external_base_url=EXTERNAL,
        llm_external_api_key=SecretStr("sk-test"),
        **fields,
    )


# ---------------------------------------------------------------- routing and the private guard


def test_everything_runs_locally_by_default() -> None:
    r = route("link_judge", private=False, settings=settings())

    assert (r.provider, r.model, r.is_local) == ("local", "local-model", True)
    assert r.base_url == "http://127.0.0.1:11434/v1"


def test_a_task_can_use_another_local_model() -> None:
    s = settings(llm_routes={"link_judge": LlmRoute(model="gemma4:e4b")})

    assert route("link_judge", private=True, settings=s).model == "gemma4:e4b"
    assert route("research_form", private=True, settings=s).model == "local-model"


def test_embeddings_use_the_embedding_model() -> None:
    r = route("embed", private=True, kind="embed", settings=settings(embed_model="nomic"))

    assert r.model == "nomic"


def test_a_task_routed_externally_goes_out_when_not_private() -> None:
    r = route("link_judge", private=False, settings=external_settings())

    assert (r.provider, r.base_url, r.model, r.api_key) == (
        "external",
        EXTERNAL,
        "big-model",
        "sk-test",
    )


def test_private_content_never_routes_externally() -> None:
    r = route("link_judge", private=True, settings=external_settings())

    assert (r.provider, r.model, r.is_local) == ("local", "local-model", True)


def test_private_content_refuses_an_ollama_that_isnt_on_this_laptop() -> None:
    s = settings(ollama_base_url="http://192.168.1.20:11434/v1")

    with pytest.raises(PrivateRoutingError):
        route("journal_chat", private=True, settings=s)
    assert route("journal_chat", private=False, settings=s).base_url.startswith("http://192")


@pytest.mark.parametrize(
    "url",
    ["http://127.0.0.1:11434/v1", "http://localhost:11434/v1", "http://[::1]:11434/v1"],
)
def test_loopback_addresses_count_as_local(url: str) -> None:
    assert route("x", private=True, settings=settings(ollama_base_url=url)).is_local


def test_check_route_refuses_a_hand_built_private_external_route() -> None:
    sneaky = Route("journal_chat", "external", EXTERNAL, "sk", "big-model", private=True)

    with pytest.raises(PrivateRoutingError):
        check_route(sneaky)
    check_route(Route("journal_chat", "external", EXTERNAL, "sk", "big-model", private=False))


async def test_the_client_refuses_private_external_requests(
    mock_ollama: list[httpx2.Request],
) -> None:
    sneaky = Route("journal_chat", "external", EXTERNAL, "sk", "big-model", private=True)

    with pytest.raises(PrivateRoutingError):
        await client.chat_json(sneaky, [{"role": "user", "content": "dear diary"}], {}, name="x")
    with pytest.raises(PrivateRoutingError):
        await client.embed(sneaky, ["dear diary"])
    assert mock_ollama == []  # nothing was sent


def test_a_missing_model_is_a_clear_setup_problem() -> None:
    with pytest.raises(LlmNotConfigured, match="LLM_MODEL"):
        route("link_judge", private=True, settings=settings(llm_model=None))
    with pytest.raises(LlmNotConfigured, match="LLM_EXTERNAL_BASE_URL"):
        route(
            "link_judge",
            private=False,
            settings=settings(llm_routes={"link_judge": LlmRoute(provider="external", model="m")}),
        )


# ---------------------------------------------------------------- prompts


def test_the_llm_check_prompt_loads() -> None:
    prompt = load("llm_check")

    assert (prompt.task, prompt.version_label, prompt.max_tokens) == ("llm_check", "v1", 120)
    assert versions("llm_check") == [1]
    [system, user] = prompt.messages({"text": "Ion thrusters erode."})
    assert system["role"] == "system" and "JSON" in system["content"]
    assert "Ion thrusters erode." in user["content"]


def test_a_retry_tells_the_model_what_was_wrong() -> None:
    [_, user] = load("llm_check").messages({"text": "t"}, previous_error="topic: too short")

    assert user["content"].endswith(
        "Your previous answer couldn't be used: topic: too short\n"
        "Answer again, following the JSON schema exactly."
    )


def test_a_missing_variable_is_an_error() -> None:
    with pytest.raises(KeyError):
        load("llm_check").messages({})


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("## system\nx\n## user\ny", "missing front matter"),
        ("---\ntask: other\nversion: 1\n---\n## system\nx\n## user\ny", "front matter says"),
        ("---\ntask: t\nversion: 1\n---\n## user\ny", "## system and a ## user"),
    ],
)
def test_malformed_prompt_files_are_refused(text: str, problem: str) -> None:
    with pytest.raises(PromptError, match=problem):
        parse(text, "t", 1)


def test_released_prompts_are_never_edited() -> None:
    released = json.loads((PROMPTS_DIR / "released.json").read_text(encoding="utf-8"))
    files = {p.relative_to(PROMPTS_DIR).as_posix(): p for p in PROMPTS_DIR.glob("*/v*.md")}

    unreleased = sorted(set(files) - set(released))
    assert unreleased == [], f"Run scripts/release_prompts.py for {unreleased}"
    for key, digest in released.items():
        assert key in files, f"{key} was released and must not be deleted"
        assert hashlib.sha256(files[key].read_bytes()).hexdigest() == digest, (
            f"{key} was edited after release; add a new version instead"
        )


# ---------------------------------------------------------------- no LLM in request handlers


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_no_request_handler_can_call_the_llm() -> None:
    """Routers enqueue jobs; only the worker talks to models (CLAUDE.md)."""
    forbidden = ("app.llm", "app.worker", "openai")
    request_side = [*(APP_DIR / "api").rglob("*.py"), APP_DIR / "main.py", APP_DIR / "serve.py"]
    for path in request_side:
        bad = [m for m in imported_modules(path) if m.startswith(forbidden)]
        assert bad == [], f"{path.name} imports {bad}"


# ---------------------------------------------------------------- end to end through the queue


def completion(content: str) -> dict[str, Any]:
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


Reply = dict[str, Any] | Exception | tuple[int, dict[str, Any]]


class FakeOllama:
    """Answers chat requests from a script of replies, and records what it was sent."""

    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []
        self.replies: list[Reply] = []

    def bodies(self) -> list[dict[str, Any]]:
        return [json.loads(r.content) for r in self.requests]

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, tuple):
            return httpx2.Response(reply[0], json=reply[1])
        return httpx2.Response(200, json=reply)


@pytest.fixture
def fake_ollama(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeOllama]:
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    get_settings.cache_clear()
    fake = FakeOllama()
    client.use_transport(httpx2.MockTransport(fake))
    yield fake
    client.use_transport(None)
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def mock_ollama(fake_ollama: FakeOllama) -> list[httpx2.Request]:
    return fake_ollama.requests


async def reachable() -> bool:
    return True


async def run_llm_check(text: str = "Ion thrusters trade thrust for efficiency.") -> Job:
    async with get_sessionmaker()() as session, session.begin():
        job_id = await queue.enqueue(session, JobSpec("llm_check", {"text": text, "private": True}))
    assert job_id is not None
    worker = Worker(get_sessionmaker(), reachable, {"llm_check": HANDLERS["llm_check"]})
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as session:
        job = await session.get(Job, job_id)
        assert job is not None
        return job


async def test_a_sample_task_runs_end_to_end_through_the_queue(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [completion('{"topic": "Space propulsion"}')]

    job = await run_llm_check()

    assert (job.status, job.output, job.attempts) == ("done", {"topic": "Space propulsion"}, 1)
    assert (job.prompt_name, job.prompt_version, job.model) == ("llm_check", "v1", "test-model")
    [body] = fake_ollama.bodies()
    assert fake_ollama.requests[0].url == "http://127.0.0.1:11434/v1/chat/completions"
    assert body["model"] == "test-model"
    assert body["reasoning_effort"] == "none"  # thinking off on the local model
    assert body["max_tokens"] == 120 and body["temperature"] == 0
    assert body["response_format"]["type"] == "json_schema"
    schema = body["response_format"]["json_schema"]["schema"]
    assert schema["required"] == ["topic"]
    assert "Ion thrusters trade thrust" in body["messages"][1]["content"]


async def test_an_invalid_answer_is_retried_once_with_the_error(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [
        completion('{"topic": ""}'),
        completion('{"topic": "Space propulsion"}'),
    ]

    job = await run_llm_check()

    assert (job.status, job.output, job.attempts, job.error) == (
        "done",
        {"topic": "Space propulsion"},
        2,
        None,
    )
    first, second = fake_ollama.bodies()
    assert "couldn't be used" not in first["messages"][1]["content"]
    retry_note = second["messages"][1]["content"]
    assert "Your previous answer couldn't be used: The output didn't validate: topic:" in retry_note
    assert 'The answer was: {"topic": ""}' in retry_note


async def test_an_answer_invalid_twice_is_parked(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [completion("not json"), completion('{"subject": "x"}')]

    job = await run_llm_check()

    assert (job.status, job.attempts) == ("parked", 2)
    assert job.error is not None and job.error.startswith("The output didn't validate:")
    assert job.output is None


async def test_an_empty_answer_counts_as_invalid(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [completion(""), completion('{"topic": "Sails"}')]

    job = await run_llm_check()

    assert (job.status, job.attempts) == ("done", 2)


async def test_a_model_that_isnt_pulled_parks_the_job(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [(404, {"error": {"message": "model 'test-model' not found"}})]

    job = await run_llm_check()

    assert job.status == "parked"
    assert job.error == "test-model isn't available at http://127.0.0.1:11434/v1: pull it first."


async def test_an_unreachable_ollama_mid_job_is_retried_later(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [httpx2.ConnectError("connection refused")]

    job = await run_llm_check()

    assert (job.status, job.attempts) == ("queued", 1)
    assert job.error is not None and job.error.startswith("APIConnectionError")
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Job).where(Job.id == job.id).values(run_after=job.created_at))
    fake_ollama.replies = [completion('{"topic": "Sails"}')]
    worker = Worker(get_sessionmaker(), reachable, {"llm_check": HANDLERS["llm_check"]})
    assert await worker.run_once()
    await worker.close()


async def test_embeddings_come_back_in_input_order(fake_ollama: FakeOllama) -> None:
    fake_ollama.replies = [
        {
            "object": "list",
            "model": "nomic",
            "data": [
                {"object": "embedding", "index": 1, "embedding": [0.0, 1.0]},
                {"object": "embedding", "index": 0, "embedding": [1.0, 0.0]},
            ],
            "usage": {"prompt_tokens": 2, "total_tokens": 2},
        }
    ]
    r = Route("embed", "local", "http://127.0.0.1:11434/v1", "ollama", "nomic", private=True)

    vectors = await client.embed(r, ["first", "second"])

    assert vectors == [[1.0, 0.0], [0.0, 1.0]]
