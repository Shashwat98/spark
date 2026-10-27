"""Quick-log mapping (P2-21, D-087): a synced quick log becomes proposed metric logs,
confirmed or dropped on the device. Ollama is a fake that answers JSON."""

import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.db import get_sessionmaker
from app.export.service import read_snapshot
from app.models import Event, Job, Metric
from app.services.errors import Invalid
from app.services.quick_logs import as_log_value
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from tests.api import new_id
from tests.factories import area, syncable, tracker
from tests.test_pipeline import FakeOllama, ollama
from tests.test_sync import change, push

__all__ = ["ollama"]  # the fixture


def later(seconds: int = 0) -> str:
    return (datetime.now(UTC) + timedelta(seconds=seconds)).isoformat()


async def run_queued() -> None:
    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"map_quick_log": HANDLERS["map_quick_log"]})
    while await worker.run_once():
        pass
    await worker.close()


async def setup_metrics() -> dict[str, uuid.UUID]:
    """Guitar (minutes practised, how it went 1–5) and Sleep (hours)."""
    music = area()
    guitar = tracker(music.id, "Guitar")
    sleep = tracker(music.id, "Sleep")
    metrics = {
        "practice": Metric(**syncable(tracker_id=guitar.id, name="Practice", type="duration")),
        "felt": Metric(**syncable(tracker_id=guitar.id, name="How it went", type="scale")),
        "sleep": Metric(**syncable(tracker_id=sleep.id, name="Sleep", type="number", unit="h")),
    }
    async with get_sessionmaker()() as session, session.begin():
        session.add(music)
        await session.flush()
        session.add_all([guitar, sleep])
        await session.flush()
        session.add_all(metrics.values())
    return {k: m.id for k, m in metrics.items()} | {"guitar": guitar.id}


def quick_log(text: str, **payload: Any) -> dict[str, Any]:
    now = later()
    return {
        "id": new_id(),
        "kind": "quick_log",
        "ts": now,
        "value_text": text,
        "payload": payload,
        "created_at": now,
        "updated_at": now,
        "origin_device": "phone",
    }


async def events(*where: Any) -> list[Event]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Event).where(*where)))


async def test_played_guitar_for_half_an_hour_proposes_guitar_30_min(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ids = await setup_metrics()
    ollama.answers = [json.dumps({"logs": [{"metric": 1, "value": 30}]})]
    log = quick_log("Played guitar for half an hour")
    assert (await push(auth_client, change("events", log)))["rejected"] == []
    assert [j.kind for j in await rows_jobs()] == ["map_quick_log"]

    await run_queued()

    [proposed] = await events(Event.kind == "metric_log")
    assert proposed.metric_id == ids["practice"]
    assert proposed.value_num == 1800  # 30 minutes, stored in seconds
    assert proposed.payload == {"status": "proposed", "source_quick_log": log["id"]}
    assert proposed.ts.isoformat() == datetime.fromisoformat(log["ts"]).isoformat()
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "1. Guitar · Practice [duration in minutes]" in prompt
    assert "3. Sleep [number (h)]" in prompt
    assert "Played guitar for half an hour" in prompt
    [job] = await rows_jobs()
    assert (job.prompt_name, job.model) == ("map_quick_log", "test-model")

    # Proposed: out of the export until confirmed.
    async with get_sessionmaker()() as session:
        assert (await read_snapshot(session)).metric_logs == []

    # Confirming on the device logs it once; the export now has it.
    confirmed = {
        "id": str(proposed.id),
        "kind": "metric_log",
        "metric_id": str(ids["practice"]),
        "ts": log["ts"],
        "value_num": 1800,
        "payload": {"status": "confirmed", "source_quick_log": log["id"]},
        "created_at": proposed.created_at.isoformat(),
        "updated_at": later(5),
        "origin_device": "phone",
    }
    assert (await push(auth_client, change("events", confirmed)))["rejected"] == []
    logs = await events(Event.kind == "metric_log")
    assert [(e.id, e.payload["status"]) for e in logs] == [(proposed.id, "confirmed")]
    async with get_sessionmaker()() as session:
        assert [e.id for e in (await read_snapshot(session)).metric_logs] == [proposed.id]

    # The same quick log isn't read again, even if the job runs twice.
    await run_again(log["id"])
    assert len(ollama.chats) == 1


async def rows_jobs() -> list[Job]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Job).where(Job.kind == "map_quick_log")))


async def run_again(event_id: str) -> None:
    from app.services import jobs as queue

    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(session, queue.JobSpec("map_quick_log", {"event_id": event_id}))
    await run_queued()


async def test_a_tracker_picked_in_the_sheet_limits_the_metrics(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ids = await setup_metrics()
    ollama.answers = [json.dumps({"logs": [{"metric": 1, "value": 45}, {"metric": 2, "value": 4}]})]
    log = quick_log("45 min, went well, 4/5", tracker_id=str(ids["guitar"]))
    await push(auth_client, change("events", log))
    await run_queued()

    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "Sleep" not in prompt
    got = {(e.metric_id, e.value_num) for e in await events(Event.kind == "metric_log")}
    assert got == {(ids["practice"], 2700), (ids["felt"], 4)}


async def test_a_value_that_doesnt_fit_is_retried_and_never_written(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ids = await setup_metrics()
    ollama.answers = [
        json.dumps({"logs": [{"metric": 2, "value": 9}]}),
        json.dumps({"logs": [{"metric": 2, "value": 5}]}),
    ]
    await push(auth_client, change("events", quick_log("Best practice ever")))
    await run_queued()

    assert "1–5 scale" in ollama.chats[1]["messages"][1]["content"]
    [proposed] = await events(Event.kind == "metric_log")
    assert (proposed.metric_id, proposed.value_num) == (ids["felt"], 5)


async def test_nothing_to_read_writes_nothing(auth_client: AsyncClient, ollama: FakeOllama) -> None:
    await setup_metrics()
    ollama.answers = [json.dumps({"logs": []})]
    await push(auth_client, change("events", quick_log("Remember to call the plumber")))
    await run_queued()
    assert await events(Event.kind == "metric_log") == []


async def test_without_metrics_the_model_isnt_asked(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    await push(auth_client, change("events", quick_log("Played guitar")))
    await run_queued()
    assert ollama.chats == []


async def test_values_are_read_the_way_logs_hold_them() -> None:
    def metric(type_: str, **fields: Any) -> Metric:
        return Metric(name="M", type=type_, **fields)

    assert as_log_value(metric("duration"), 90) == (5400, None)
    assert as_log_value(metric("boolean"), True) == (1, None)
    assert as_log_value(metric("choice", options={"choices": ["calm", "busy"]}), "calm") == (
        None,
        "calm",
    )
    for m, bad in [
        (metric("scale"), 7),
        (metric("boolean"), 3),
        (metric("number"), "lots"),
        (metric("choice", options={"choices": ["calm"]}), "wild"),
    ]:
        with pytest.raises(Invalid):
            as_log_value(m, bad)
