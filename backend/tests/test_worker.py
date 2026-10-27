"""The job queue and worker (P2-03, D-063, D-064)."""

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

import httpx
from httpx import AsyncClient
from sqlalchemy import select, text, update

from app.db import get_sessionmaker
from app.models import Job, Node
from app.models.jobs import PRIORITY_BACKGROUND, PRIORITY_INTERACTIVE, PRIORITY_POST_SYNC
from app.services import jobs as queue
from app.services.jobs import JobSpec
from app.worker.handlers import HandlerSpec, InvalidOutput, JobContext, Park, Transient
from app.worker.runner import TRANSIENT_DELAYS, Worker
from tests.api import new_id
from tests.test_sync import at, change, push

Run = Callable[[JobContext], Awaitable[dict[str, Any] | None]]


async def reachable() -> bool:
    return True


def worker(
    handlers: dict[str, HandlerSpec],
    ollama: Callable[[], Awaitable[bool]] = reachable,
    **kwargs: Any,
) -> Worker:
    return Worker(get_sessionmaker(), ollama, handlers, poll_seconds=0.01, **kwargs)


async def add(*specs: JobSpec) -> list[uuid.UUID]:
    ids = []
    async with get_sessionmaker()() as session, session.begin():
        for spec in specs:
            job_id = await queue.enqueue(session, spec)
            assert job_id is not None
            ids.append(job_id)
    return ids


async def job(job_id: uuid.UUID) -> Job:
    async with get_sessionmaker()() as session:
        found = await session.get(Job, job_id)
        assert found is not None
        return found


async def all_jobs() -> list[Job]:
    async with get_sessionmaker()() as session:
        return list((await session.scalars(select(Job).order_by(Job.created_at))).all())


async def make_due(job_id: uuid.UUID) -> None:
    """Skip a retry's backoff."""
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Job).where(Job.id == job_id).values(run_after=text("now() - interval '1s'"))
        )


async def drain(w: Worker, limit: int = 50) -> int:
    ran = 0
    while ran < limit and await w.run_once():
        ran += 1
    await w.close()
    return ran


async def _ok(ctx: JobContext) -> dict[str, Any]:
    return {"ok": True}


def recorder(log: list[str]) -> Run:
    async def run(ctx: JobContext) -> dict[str, Any]:
        log.append(ctx.input["name"])
        return {"seen": ctx.input["name"]}

    return run


# ---------------------------------------------------------------- the queue


async def test_the_same_work_is_queued_once() -> None:
    spec = JobSpec("embed", {"node_id": "n1"}, dedupe_key="embed:n1")
    [first] = await add(spec)
    async with get_sessionmaker()() as session, session.begin():
        assert await queue.enqueue(session, spec) is None

    await drain(worker({"embed": HandlerSpec(_ok, uses_llm=False)}))
    assert (await job(first)).status == "done"
    [again] = await add(spec)  # finished work can be queued again
    assert again != first


async def test_jobs_run_by_priority_then_age() -> None:
    order: list[str] = []
    await add(
        JobSpec("work", {"name": "background"}, PRIORITY_BACKGROUND),
        JobSpec("work", {"name": "chat"}, PRIORITY_INTERACTIVE),
        JobSpec("work", {"name": "mapping"}, PRIORITY_POST_SYNC),
        JobSpec("work", {"name": "chat 2"}, PRIORITY_INTERACTIVE),
    )

    await drain(worker({"work": HandlerSpec(recorder(order), uses_llm=False)}))

    assert order == ["chat", "chat 2", "mapping", "background"]


async def test_output_and_prompt_are_recorded() -> None:
    async def run(ctx: JobContext) -> dict[str, Any]:
        ctx.record_prompt("link_judge", "v1", "qwen3.5:4b")
        return {"related": True}

    [job_id] = await add(JobSpec("judge"))
    await drain(worker({"judge": HandlerSpec(run, uses_llm=True)}))

    done = await job(job_id)
    assert (done.status, done.output, done.attempts) == ("done", {"related": True}, 1)
    assert (done.prompt_name, done.prompt_version, done.model) == ("link_judge", "v1", "qwen3.5:4b")
    assert done.finished_at is not None and done.lease_until is None


async def test_kinds_without_a_handler_wait_in_the_queue() -> None:
    [job_id] = await add(JobSpec("ingest_node"))

    assert await drain(worker({"embed": HandlerSpec(_ok, uses_llm=False)})) == 0
    assert (await job(job_id)).status == "queued"


async def test_a_job_isnt_claimed_before_run_after() -> None:
    [job_id] = await add(JobSpec("work", {"name": "later"}))
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Job).where(Job.id == job_id).values(run_after=text("now() + interval '1h'"))
        )

    assert await drain(worker({"work": HandlerSpec(recorder([]), uses_llm=False)})) == 0


# ---------------------------------------------------------------- one LLM job at a time


async def test_two_workers_never_run_two_llm_jobs_at_once() -> None:
    running = 0
    peak = 0
    plain_ran_during_llm = False

    async def llm(ctx: JobContext) -> None:
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        await asyncio.sleep(0.05)
        running -= 1

    async def plain(ctx: JobContext) -> None:
        nonlocal plain_ran_during_llm
        plain_ran_during_llm |= running > 0
        await asyncio.sleep(0.01)

    handlers = {"llm": HandlerSpec(llm, uses_llm=True), "plain": HandlerSpec(plain, uses_llm=False)}
    await add(*[JobSpec("llm") for _ in range(6)], *[JobSpec("plain") for _ in range(6)])

    stop = asyncio.Event()
    workers = [worker(handlers), worker(handlers)]
    tasks = [asyncio.create_task(w.run_forever(stop)) for w in workers]
    for _ in range(500):  # up to ~10 s
        if all(j.status == "done" for j in await all_jobs()):
            break
        await asyncio.sleep(0.02)
    stop.set()
    await asyncio.gather(*tasks)

    assert all(j.status == "done" for j in await all_jobs())
    assert peak == 1
    assert plain_ran_during_llm  # other work isn't held up by the LLM


# ---------------------------------------------------------------- retries


async def test_invalid_output_is_retried_once_with_the_error_then_parked() -> None:
    seen: list[str | None] = []

    async def run(ctx: JobContext) -> None:
        seen.append(ctx.previous_error)
        raise InvalidOutput("related: field required")

    [job_id] = await add(JobSpec("judge"))
    w = worker({"judge": HandlerSpec(run, uses_llm=True)})
    await drain(w)

    parked = await job(job_id)
    assert (parked.status, parked.attempts) == ("parked", 2)
    assert parked.error == "The output didn't validate: related: field required"
    assert seen == [None, "The output didn't validate: related: field required"]


async def test_invalid_output_then_a_good_answer_is_done() -> None:
    async def run(ctx: JobContext) -> dict[str, Any]:
        if ctx.attempt == 1:
            raise InvalidOutput("bad")
        return {"fixed": True}

    [job_id] = await add(JobSpec("judge"))
    await drain(worker({"judge": HandlerSpec(run, uses_llm=True)}))

    done = await job(job_id)
    assert (done.status, done.output, done.error) == ("done", {"fixed": True}, None)


async def test_network_errors_retry_three_times_with_backoff_then_park() -> None:
    async def run(ctx: JobContext) -> None:
        raise httpx.ConnectError("connection refused")

    [job_id] = await add(JobSpec("fetch"))
    w = worker({"fetch": HandlerSpec(run, uses_llm=False)})
    delays = []
    for _ in range(len(TRANSIENT_DELAYS)):
        assert await w.run_once()
        queued = await job(job_id)
        assert queued.status == "queued"
        async with get_sessionmaker()() as session:
            delays.append(
                await session.scalar(
                    text("SELECT run_after - now() FROM jobs WHERE id = :id"), {"id": job_id}
                )
            )
        assert not await w.run_once()  # not before its backoff
        await make_due(job_id)
    assert await w.run_once()
    await w.close()

    parked = await job(job_id)
    assert (parked.status, parked.attempts) == ("parked", 4)
    assert parked.error == "ConnectError: connection refused"
    for delay, expected in zip(delays, TRANSIENT_DELAYS, strict=True):
        assert expected - timedelta(seconds=5) < delay <= expected


async def test_transient_is_retried_like_a_network_error() -> None:
    async def run(ctx: JobContext) -> dict[str, Any]:
        if ctx.attempt == 1:
            raise Transient("arXiv answered 503")
        return {}

    [job_id] = await add(JobSpec("fetch"))
    w = worker({"fetch": HandlerSpec(run, uses_llm=False)})
    await w.run_once()
    await make_due(job_id)
    await drain(w)

    assert (await job(job_id)).status == "done"


async def test_park_stops_at_once_with_the_reason() -> None:
    async def run(ctx: JobContext) -> None:
        raise Park("This PDF has no text layer; it needs OCR.")

    [job_id] = await add(JobSpec("pdf"))
    await drain(worker({"pdf": HandlerSpec(run, uses_llm=False)}))

    parked = await job(job_id)
    assert (parked.status, parked.attempts) == ("parked", 1)
    assert parked.error == "This PDF has no text layer; it needs OCR."


async def test_a_bug_fails_the_job_without_retrying() -> None:
    async def run(ctx: JobContext) -> None:
        raise KeyError("node_id")

    [job_id] = await add(JobSpec("work"))
    await drain(worker({"work": HandlerSpec(run, uses_llm=False)}))

    failed = await job(job_id)
    assert (failed.status, failed.attempts, failed.error) == ("failed", 1, "KeyError: 'node_id'")


# ---------------------------------------------------------------- Ollama


async def test_llm_jobs_wait_while_ollama_is_down_and_other_work_goes_on() -> None:
    checks = 0
    up = False

    async def ollama() -> bool:
        nonlocal checks
        checks += 1
        return up

    now = [0.0]
    handlers = {"llm": HandlerSpec(_ok, uses_llm=True), "plain": HandlerSpec(_ok, uses_llm=False)}
    [llm_job, plain_job] = await add(JobSpec("llm", priority=10), JobSpec("plain", priority=100))
    w = worker(handlers, ollama, clock=lambda: now[0])

    assert await w.run_once()  # the plain job, though the LLM job is more urgent
    assert (await job(plain_job)).status == "done"
    assert not await w.run_once()
    llm_waiting = await job(llm_job)
    assert (llm_waiting.status, llm_waiting.attempts) == ("queued", 0)
    assert checks == 1  # backing off: not checked again yet

    up = True
    now[0] = 5.0
    assert await w.run_once()
    await w.close()
    assert checks == 2
    assert (await job(llm_job)).status == "done"


async def test_ollama_isnt_checked_when_there_is_no_llm_work() -> None:
    checks = 0

    async def ollama() -> bool:
        nonlocal checks
        checks += 1
        return True

    await add(JobSpec("plain"))
    w = worker(
        {"llm": HandlerSpec(_ok, uses_llm=True), "plain": HandlerSpec(_ok, uses_llm=False)},
        ollama,
    )
    await drain(w)

    assert checks == 0


# ---------------------------------------------------------------- restarts


async def expire_leases() -> None:
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Job)
            .where(Job.status == "running")
            .values(lease_until=text("now() - interval '1s'"))
        )


async def test_a_job_from_a_worker_that_died_mid_job_is_done_once() -> None:
    runs: list[int] = []

    async def run(ctx: JobContext) -> dict[str, Any]:
        runs.append(ctx.attempt)
        return {"attempt": ctx.attempt}

    [job_id] = await add(JobSpec("work"))
    # A worker claims the job and dies before finishing (no result, no release).
    async with get_sessionmaker()() as session, session.begin():
        dead_claim = await queue.claim(session, ["work"], timedelta(minutes=2))
    assert dead_claim is not None
    await expire_leases()

    w = worker({"work": HandlerSpec(run, uses_llm=False)})
    assert await w.recover() == 1
    await drain(w)

    done = await job(job_id)
    assert (done.status, done.output, runs) == ("done", {"attempt": 2}, [2])
    # The dead claim's late result, if it ever came, is dropped.
    async with get_sessionmaker()() as session, session.begin():
        assert not await queue.complete(session, job_id, dead_claim.attempts, {"late": 1}, {})
    assert (await job(job_id)).output == {"attempt": 2}


async def test_a_job_that_keeps_killing_the_worker_is_parked() -> None:
    [job_id] = await add(JobSpec("work"))
    for _ in range(queue.MAX_CRASH_ATTEMPTS):
        async with get_sessionmaker()() as session, session.begin():
            assert await queue.claim(session, ["work"], timedelta(minutes=2)) is not None
        await expire_leases()
        async with get_sessionmaker()() as session, session.begin():
            await queue.recover_expired(session)

    parked = await job(job_id)
    assert (parked.status, parked.attempts) == ("parked", queue.MAX_CRASH_ATTEMPTS)
    assert "stopped in the middle" in (parked.error or "")


async def test_stopping_the_worker_hands_the_running_job_back() -> None:
    started = asyncio.Event()

    async def slow(ctx: JobContext) -> None:
        started.set()
        await asyncio.sleep(60)

    [job_id] = await add(JobSpec("work"))
    w = worker({"work": HandlerSpec(slow, uses_llm=True)})
    task = asyncio.create_task(w.run_forever(asyncio.Event()))
    await asyncio.wait_for(started.wait(), 5)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

    back = await job(job_id)
    assert (back.status, back.attempts, back.lease_until) == ("queued", 0, None)
    # The LLM lock went with the worker: another worker can take the job.
    assert await drain(worker({"work": HandlerSpec(_ok, uses_llm=True)})) == 1


async def test_a_long_job_keeps_its_lease() -> None:
    async def slow(ctx: JobContext) -> None:
        await asyncio.sleep(0.5)

    [job_id] = await add(JobSpec("work"))
    w = worker({"work": HandlerSpec(slow, uses_llm=False)}, lease=timedelta(seconds=0.3))
    run = asyncio.create_task(w.run_once())
    await asyncio.sleep(0.4)  # past the first lease; the heartbeat has extended it
    assert await w.recover() == 0
    await run
    await w.close()

    assert (await job(job_id)).status == "done"


# ---------------------------------------------------------------- work for synced rows


async def queued_kinds() -> list[tuple[str, int, dict[str, Any]]]:
    return [(j.kind, j.priority, j.input) for j in await all_jobs()]


async def test_a_capture_from_the_phone_queues_its_ingestion(auth_client: AsyncClient) -> None:
    node = {
        "id": new_id(),
        "type": "source",
        "source_url": "https://arxiv.org/abs/2401.00001",
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }

    await push(auth_client, change("nodes", node))
    await push(auth_client, change("nodes", node))  # re-sent: nothing new

    assert await queued_kinds() == [("ingest_node", 100, {"node_id": node["id"]})]


async def test_a_journal_entry_from_the_phone_is_read_too(auth_client: AsyncClient) -> None:
    """Journal entries are chunked and embedded for search and chat (P2-17, D-083)."""
    node = {
        "id": new_id(),
        "type": "journal_entry",
        "title": "Evening, 14 Oct",
        "body": "Spent the evening reading about plasma propulsion again.",
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }

    await push(auth_client, change("nodes", node))

    assert await queued_kinds() == [("ingest_node", 100, {"node_id": node["id"]})]
    async with get_sessionmaker()() as session:
        stored = await session.get(Node, uuid.UUID(node["id"]))
        assert stored is not None and stored.private  # private by default, so read locally


async def test_editing_a_captures_text_queues_it_again_once(auth_client: AsyncClient) -> None:
    node = {
        "id": new_id(),
        "type": "idea",
        "body": "Sails pushed by light",
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }
    await push(auth_client, change("nodes", node))
    edited = node | {"body": "Sails and lasers", "updated_at": at(1)}
    await push(auth_client, change("nodes", edited))
    await push(auth_client, change("nodes", node | {"status": "archived", "updated_at": at(2)}))

    # Still queued, so the edit doesn't add a second job; archiving changes no content.
    assert [k for k, _, _ in await queued_kinds()] == ["ingest_node"]


async def test_a_quick_log_queues_its_mapping(auth_client: AsyncClient) -> None:
    event = {
        "id": new_id(),
        "kind": "quick_log",
        "value_text": "Played guitar for half an hour",
        "ts": at(0),
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }

    await push(auth_client, change("events", event))

    assert await queued_kinds() == [("map_quick_log", 50, {"event_id": event["id"]})]


async def test_tombstones_and_rejected_rows_queue_nothing(auth_client: AsyncClient) -> None:
    node = {
        "id": new_id(),
        "type": "note",
        "body": "gone",
        "created_at": at(0),
        "updated_at": at(0),
        "deleted_at": at(0),
        "origin_device": "phone",
    }
    bad = {"id": new_id(), "type": "source", "created_at": at(0), "updated_at": at(0)}

    result = await push(auth_client, change("nodes", node), change("nodes", bad))

    assert len(result["rejected"]) == 1
    assert await queued_kinds() == []


def test_a_distill_request_queues_the_distill() -> None:
    row = type(
        "Row",
        (),
        {"id": "e1", "kind": "distill_requested", "node_id": "j1", "deleted_at": None},
    )()

    [spec] = queue.jobs_for(queue.Arrival("events", row, created=True))

    assert spec == JobSpec(
        "distill_journal", {"event_id": "e1", "node_id": "j1"}, 50, "distill_journal:j1"
    )
