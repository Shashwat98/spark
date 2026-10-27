"""Spark's tracker sketch (P2-22, D-088): a sentence → a validated sketch, nothing saved."""

import json
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import ValidationError
from sqlalchemy import func, select

from app.db import get_sessionmaker
from app.models import Metric, Tracker
from app.services.sketch import Drafted
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from tests.factories import area
from tests.test_pipeline import FakeOllama, ollama

__all__ = ["ollama"]  # the fixture

SLEEP: dict[str, Any] = {
    "name": "Sleep",
    "cadence": "daily",
    "days": [],
    "metrics": [{"name": "Hours", "type": "number", "unit": "h", "aim": 7.5, "aim_per": "day"}],
}
GUITAR = {
    "name": "Guitar",
    "cadence": "days",
    "days": [6, 2, 4],
    "metrics": [
        {"name": "Practice", "type": "duration", "aim": 20},
        {"name": "How it went", "type": "scale", "low": "rough", "high": "flowing"},
    ],
}


async def run_queued() -> None:
    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"sketch_trackers": HANDLERS["sketch_trackers"]})
    while await worker.run_once():
        pass
    await worker.close()


async def sketch_for(client: AsyncClient, text: str) -> dict[str, Any]:
    started = await client.post("/api/trackers/propose", json={"text": text})
    assert started.status_code == 202, started.text
    await run_queued()
    return dict((await client.get(f"/api/trackers/propose/{started.json()['job_id']}")).json())


async def test_a_sentence_becomes_a_sketch_in_the_stored_shape(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    health = area("Health")
    async with get_sessionmaker()() as session, session.begin():
        session.add(health)
    ollama.answers = [
        json.dumps(
            {
                "areas": [
                    {"name": "health", "trackers": [SLEEP]},
                    {"name": "Music", "trackers": [GUITAR]},
                ]
            }
        )
    ]

    out = await sketch_for(auth_client, "Sleep 7½ hours, and guitar on Tue, Thu and Sat")

    assert out["status"] == "done"
    areas = out["sketch"]["areas"]
    assert [(a["name"], a["area_id"]) for a in areas] == [
        ("health", str(health.id)),
        ("Music", None),
    ]
    sleep = areas[0]["trackers"][0]
    assert sleep == {
        "name": "Sleep",
        "cadence": "daily",
        "cadence_days": None,
        "metrics": [
            {
                "name": "Hours",
                "type": "number",
                "unit": "h",
                "options": None,
                "target": {"value": 7.5, "per": "day", "direction": "at_least"},
            }
        ],
    }
    guitar = areas[1]["trackers"][0]
    assert guitar["cadence_days"] == [2, 4, 6]
    assert guitar["metrics"][0]["target"]["value"] == 1200  # 20 minutes, in seconds
    assert guitar["metrics"][1]["options"] == {"labels": {"1": "rough", "5": "flowing"}}
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "Their existing areas: Health" in prompt and "guitar on Tue" in prompt
    async with get_sessionmaker()() as session:  # nothing is saved until it's kept
        assert await session.scalar(select(func.count()).select_from(Tracker)) == 0
        assert await session.scalar(select(func.count()).select_from(Metric)) == 0


async def test_a_sketch_that_breaks_the_rules_is_retried(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    weekly = {**SLEEP, "cadence": "weekly", "days": [1, 3]}
    ollama.answers = [
        json.dumps({"areas": [{"name": "Health", "trackers": [weekly]}]}),
        json.dumps({"areas": [{"name": "Health", "trackers": [SLEEP]}]}),
    ]
    out = await sketch_for(auth_client, "Sleep, checked weekly")
    assert out["status"] == "done"
    assert "exactly one day" in ollama.chats[1]["messages"][1]["content"]


def test_the_limits() -> None:
    def drafted(*trackers: dict[str, Any]) -> dict[str, Any]:
        return {"areas": [{"name": "Health", "trackers": list(trackers)}]}

    Drafted.model_validate(drafted(SLEEP, GUITAR))
    bad = [
        drafted(*[{**SLEEP, "name": f"T{i}"} for i in range(7)]),  # more than 6 trackers
        drafted({**SLEEP, "metrics": SLEEP["metrics"] * 5}),  # more than 4 metrics
        drafted({**SLEEP, "metrics": []}),  # no metric
        drafted({**SLEEP, "metrics": [{"name": "Mood", "type": "choice", "choices": ["ok"]}]}),
        drafted({**SLEEP, "metrics": [{"name": "Done", "type": "boolean"}] * 2}),  # same name
        {
            "areas": [
                {"name": "Health", "trackers": [SLEEP]},
                {"name": "health", "trackers": [GUITAR]},
            ]
        },
    ]
    for value in bad:
        with pytest.raises(ValidationError):
            Drafted.model_validate(value)


async def test_the_request_is_checked(auth_client: AsyncClient) -> None:
    assert (await auth_client.post("/api/trackers/propose", json={"text": ""})).status_code == 422
