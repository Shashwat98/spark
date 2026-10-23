"""AI status for the app (P2-05, D-071): the worker's heartbeat, /llm/status and /jobs."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import update

from app.api import llm as llm_api
from app.db import get_sessionmaker
from app.models import Job, Setting
from app.services import ai_status
from app.services import jobs as queue
from app.services.jobs import JobSpec
from app.worker.handlers import HandlerSpec, JobContext
from app.worker.runner import Worker


async def _ok(ctx: JobContext) -> None:
    return None


HANDLERS = {"llm_check": HandlerSpec(_ok, uses_llm=True), "embed": HandlerSpec(_ok, uses_llm=False)}


async def announce(**kwargs: Any) -> None:
    async with get_sessionmaker()() as session, session.begin():
        await ai_status.announce(session, ["llm_check", "embed"], ["llm_check"], **kwargs)


async def add(*kinds: str, status: str = "queued") -> None:
    async with get_sessionmaker()() as session, session.begin():
        for kind in kinds:
            job_id = await queue.enqueue(session, JobSpec(kind))
            if status != "queued":
                await session.execute(
                    update(Job)
                    .where(Job.id == job_id)
                    .values(status=status, started_at=datetime.now(UTC))
                )


async def status(ollama: bool = True) -> ai_status.AiStatus:
    async with get_sessionmaker()() as session:
        return await ai_status.status(session, ollama)


# ---------------------------------------------------------------- the status


async def test_nothing_running_and_no_worker_yet() -> None:
    s = await status()

    assert (s.worker_running, s.available, s.working, s.paused, s.current_kind) == (
        False,
        False,
        0,
        0,
        None,
    )


async def test_work_the_worker_can_run_counts_as_working() -> None:
    await announce()
    await add("llm_check", "embed")
    await add("llm_check", status="running")

    s = await status()

    assert (s.available, s.working, s.paused, s.current_kind) == (True, 3, 0, "llm_check")


async def test_kinds_without_a_handler_wait_quietly() -> None:
    await announce()
    await add("ingest_node", "ingest_node", "map_quick_log")

    s = await status()

    assert (s.working, s.paused) == (0, 0)


async def test_llm_work_pauses_while_ollama_is_down_and_the_rest_goes_on() -> None:
    await announce()
    await add("llm_check", "llm_check", "embed")

    s = await status(ollama=False)

    assert (s.available, s.working, s.paused) == (False, 1, 2)


async def test_everything_pauses_when_the_worker_has_stopped() -> None:
    await announce(running=False)
    await add("llm_check", "embed")

    s = await status()

    assert (s.worker_running, s.working, s.paused) == (False, 0, 2)


async def test_a_worker_that_stopped_announcing_counts_as_stopped() -> None:
    await announce()
    stale = (datetime.now(UTC) - ai_status.WORKER_STALE_AFTER - timedelta(seconds=1)).isoformat()
    async with get_sessionmaker()() as session, session.begin():
        row = await session.get(Setting, ai_status.WORKER_KEY)
        assert row is not None
        row.value = row.value | {"seen_at": stale}
    await add("embed")

    s = await status()

    assert (s.worker_running, s.paused) == (False, 1)


async def test_parked_jobs_are_counted() -> None:
    await add("llm_check", "embed", status="parked")

    assert (await status()).parked == 2


# ---------------------------------------------------------------- the worker announces itself


async def test_the_worker_announces_while_running_and_when_it_stops() -> None:
    async def up() -> bool:
        return True

    stop = asyncio.Event()
    worker = Worker(get_sessionmaker(), up, HANDLERS, poll_seconds=0.01)
    task = asyncio.create_task(worker.run_forever(stop))
    for _ in range(100):
        if (await status()).worker_running:
            break
        await asyncio.sleep(0.02)
    assert (await status()).worker_running

    stop.set()
    await task

    async with get_sessionmaker()() as session:
        info = await ai_status.worker_info(session)
    assert (info.running, info.kinds, info.llm_kinds) == (
        False,
        frozenset({"llm_check", "embed"}),
        frozenset({"llm_check"}),
    )


# ---------------------------------------------------------------- the API


@pytest.fixture
def ollama_down(monkeypatch: pytest.MonkeyPatch) -> None:
    async def down(root: str) -> bool:
        return False

    llm_api._ollama_cache.clear()
    monkeypatch.setattr(llm_api, "ollama_reachable", down)


@pytest.fixture
def ollama_up(monkeypatch: pytest.MonkeyPatch) -> None:
    async def up(root: str) -> bool:
        return True

    llm_api._ollama_cache.clear()
    monkeypatch.setattr(llm_api, "ollama_reachable", up)


async def test_status_endpoint_when_all_is_well(auth_client: AsyncClient, ollama_up: None) -> None:
    await announce()
    await add("llm_check", status="running")

    response = await auth_client.get("/api/llm/status")

    assert response.status_code == 200
    body = response.json()
    assert body | {"current_job": None} == {
        "ollama_reachable": True,
        "worker_running": True,
        "available": True,
        "working": 1,
        "paused": 0,
        "current_job": None,
        "parked": 0,
    }
    assert body["current_job"]["kind"] == "llm_check"


async def test_status_endpoint_when_ollama_is_stopped(
    auth_client: AsyncClient, ollama_down: None
) -> None:
    await announce()
    await add("llm_check")

    body = (await auth_client.get("/api/llm/status")).json()

    assert (body["ollama_reachable"], body["available"], body["paused"]) == (False, False, 1)


async def test_the_ollama_check_is_cached(
    auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = 0

    async def counted(root: str) -> bool:
        nonlocal calls
        calls += 1
        return True

    llm_api._ollama_cache.clear()
    monkeypatch.setattr(llm_api, "ollama_reachable", counted)
    for _ in range(3):
        await auth_client.get("/api/llm/status")

    assert calls == 1


async def test_status_and_jobs_need_sign_in(client: AsyncClient) -> None:
    assert (await client.get("/api/llm/status")).status_code == 401
    assert (await client.get("/api/jobs")).status_code == 401


async def test_jobs_list_newest_first_and_by_status(auth_client: AsyncClient) -> None:
    await add("embed")
    await add("llm_check", status="parked")

    everything = (await auth_client.get("/api/jobs")).json()
    parked = (await auth_client.get("/api/jobs", params={"status": "parked"})).json()

    assert [j["kind"] for j in everything] == ["llm_check", "embed"]
    assert [(j["kind"], j["status"]) for j in parked] == [("llm_check", "parked")]
    assert set(parked[0]) >= {"id", "attempts", "error", "prompt_version", "model"}
    assert (await auth_client.get("/api/jobs", params={"status": "nope"})).status_code == 422
