"""Events API (P1-05): metric logs checked against the metric's type, and quick logs."""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.api import make_area, make_metric, make_tracker, new_id


@pytest.fixture
async def tracker(auth_client: AsyncClient) -> dict[str, Any]:
    area = await make_area(auth_client, name="Health")
    return await make_tracker(auth_client, area["id"], name="Sleep")


@pytest.fixture
async def metrics(auth_client: AsyncClient, tracker: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """One metric of each type, keyed by type."""
    tid = tracker["id"]
    return {
        "boolean": await make_metric(auth_client, tid, name="Stretched", type="boolean"),
        "number": await make_metric(auth_client, tid, name="Hours", type="number", unit="h"),
        "scale": await make_metric(auth_client, tid, name="Quality", type="scale"),
        "duration": await make_metric(auth_client, tid, name="Nap", type="duration"),
        "choice": await make_metric(
            auth_client, tid, name="Lunch", type="choice", options={"choices": ["rice", "roti"]}
        ),
        "text": await make_metric(auth_client, tid, name="Note", type="text"),
    }


async def log(client: AsyncClient, **fields: Any) -> Any:
    return await client.post("/api/events", json={"id": new_id(), "kind": "metric_log"} | fields)


# ---------------------------------------------------------------- metric logs


@pytest.mark.parametrize(
    ("metric_type", "value"),
    [
        ("boolean", {"value_num": 1}),
        ("boolean", {"value_num": 0}),
        ("number", {"value_num": 7.5}),
        ("number", {"value_num": -2}),
        ("scale", {"value_num": 1}),
        ("scale", {"value_num": 5}),
        ("duration", {"value_num": 1800}),
        ("duration", {"value_num": 0}),
        ("choice", {"value_text": "roti"}),
        ("text", {"value_text": "  slept with the window open  "}),
    ],
)
async def test_valid_metric_logs(
    auth_client: AsyncClient,
    metrics: dict[str, dict[str, Any]],
    metric_type: str,
    value: dict[str, Any],
) -> None:
    response = await log(auth_client, metric_id=metrics[metric_type]["id"], **value)

    assert response.status_code == 201, response.text
    event = response.json()
    assert event["kind"] == "metric_log"
    assert event["metric_id"] == metrics[metric_type]["id"]
    if "value_text" in value:
        assert event["value_text"] == value["value_text"].strip()
        assert event["value_num"] is None
    else:
        assert event["value_num"] == value["value_num"]
        assert event["value_text"] is None


@pytest.mark.parametrize(
    ("metric_type", "value", "message"),
    [
        ("boolean", {"value_num": 2}, "Stretched is yes or no: send 1 or 0."),
        ("boolean", {"value_text": "yes"}, "Stretched takes a number, not text."),
        ("scale", {"value_num": 7}, "Quality is a 1–5 scale; got 7."),
        ("scale", {"value_num": 0}, "Quality is a 1–5 scale; got 0."),
        ("scale", {"value_num": 2.5}, "Quality is a 1–5 scale; got 2.5."),
        ("duration", {"value_num": -60}, "Nap is a duration in seconds and can't be negative."),
        ("number", {}, "Hours needs a value."),
        ("choice", {"value_text": "dal"}, "Lunch is one of: rice, roti. Got “dal”."),
        ("choice", {"value_num": 1}, "Lunch takes text, not a number."),
        ("text", {"value_text": "   "}, "Note needs a value."),
    ],
)
async def test_invalid_values_are_rejected_with_clear_messages(
    auth_client: AsyncClient,
    metrics: dict[str, dict[str, Any]],
    metric_type: str,
    value: dict[str, Any],
    message: str,
) -> None:
    response = await log(auth_client, metric_id=metrics[metric_type]["id"], **value)

    assert response.status_code == 422
    assert response.json()["detail"] == message


async def test_a_metric_log_needs_an_existing_metric(auth_client: AsyncClient) -> None:
    missing = await log(auth_client, metric_id=new_id(), value_num=1)
    no_metric = await log(auth_client, value_num=1)

    assert missing.status_code == no_metric.status_code == 422
    assert no_metric.json()["detail"] == "A metric log needs a metric_id."


async def test_archived_metrics_still_take_logs(
    auth_client: AsyncClient, metrics: dict[str, dict[str, Any]]
) -> None:
    hours = metrics["number"]
    await auth_client.post(
        f"/api/metrics/{hours['id']}/new-version", json={"id": new_id(), "type": "duration"}
    )

    response = await log(auth_client, metric_id=hours["id"], value_num=7)

    assert response.status_code == 201


async def test_backdated_logs(auth_client: AsyncClient, metrics: dict[str, dict[str, Any]]) -> None:
    response = await log(
        auth_client, metric_id=metrics["scale"]["id"], value_num=4, ts="2026-10-20T07:30:00+05:30"
    )

    assert response.status_code == 201
    event = response.json()
    assert event["ts"] == "2026-10-20T02:00:00Z"
    assert event["created_at"] > event["ts"]


async def test_ts_defaults_to_now(
    auth_client: AsyncClient, metrics: dict[str, dict[str, Any]]
) -> None:
    event = (await log(auth_client, metric_id=metrics["boolean"]["id"], value_num=1)).json()

    assert event["ts"] == event["created_at"]


async def test_duplicate_event_id_is_a_conflict(
    auth_client: AsyncClient, metrics: dict[str, dict[str, Any]]
) -> None:
    event_id = new_id()
    body = {"id": event_id, "metric_id": metrics["boolean"]["id"], "value_num": 1}

    first = await log(auth_client, **body)
    again = await log(auth_client, **body)

    assert first.status_code == 201
    assert again.status_code == 409


async def test_kinds_from_later_tickets_are_not_accepted_yet(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/events", json={"id": new_id(), "kind": "review_completed"}
    )

    assert response.status_code == 422


# ---------------------------------------------------------------- quick logs


async def test_quick_log_is_raw_text_with_no_metric(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/events",
        json={"id": new_id(), "kind": "quick_log", "value_text": "Guitar 30 min, felt good"},
    )

    assert response.status_code == 201
    event = response.json()
    assert event["value_text"] == "Guitar 30 min, felt good"
    assert event["metric_id"] is None
    assert event["payload"] == {}


async def test_quick_log_attached_to_a_tracker(
    auth_client: AsyncClient, tracker: dict[str, Any]
) -> None:
    response = await auth_client.post(
        "/api/events",
        json={
            "id": new_id(),
            "kind": "quick_log",
            "value_text": "Woke up twice",
            "payload": {"tracker_id": tracker["id"]},
        },
    )

    assert response.status_code == 201
    assert response.json()["payload"] == {"tracker_id": tracker["id"]}


@pytest.mark.parametrize(
    "fields",
    [
        {"value_text": "   "},
        {},
        {"value_text": "x", "value_num": 3},
        {"value_text": "x", "payload": {"tracker_id": "not-an-id"}},
        {"value_text": "x", "payload": {"tracker_id": "00000000-0000-0000-0000-000000000000"}},
    ],
)
async def test_invalid_quick_logs(auth_client: AsyncClient, fields: dict[str, Any]) -> None:
    response = await auth_client.post(
        "/api/events", json={"id": new_id(), "kind": "quick_log"} | fields
    )

    assert response.status_code == 422


# ---------------------------------------------------------------- listing


async def test_list_by_metric_and_time_range(
    auth_client: AsyncClient, metrics: dict[str, dict[str, Any]]
) -> None:
    scale = metrics["scale"]["id"]
    for day, value in [(18, 2), (19, 3), (20, 4), (21, 5)]:
        await log(auth_client, metric_id=scale, value_num=value, ts=f"2026-10-{day}T08:00:00Z")
    await log(
        auth_client, metric_id=metrics["boolean"]["id"], value_num=1, ts="2026-10-19T08:00:00Z"
    )

    response = await auth_client.get(
        "/api/events",
        params={"metric_id": scale, "from": "2026-10-19T00:00:00Z", "to": "2026-10-21T00:00:00Z"},
    )

    assert response.status_code == 200
    assert [e["value_num"] for e in response.json()] == [3, 4]


async def test_list_quick_logs(
    auth_client: AsyncClient, metrics: dict[str, dict[str, Any]]
) -> None:
    await log(auth_client, metric_id=metrics["boolean"]["id"], value_num=1)
    for text in ("first", "second"):
        await auth_client.post(
            "/api/events", json={"id": new_id(), "kind": "quick_log", "value_text": text}
        )

    quick = (await auth_client.get("/api/events", params={"kind": "quick_log"})).json()

    assert [e["value_text"] for e in quick] == ["first", "second"]


async def test_list_rejects_naive_datetimes_and_unknown_kinds(auth_client: AsyncClient) -> None:
    naive = await auth_client.get("/api/events", params={"from": "2026-10-19T00:00:00"})
    unknown = await auth_client.get("/api/events", params={"kind": "nap"})

    assert naive.status_code == unknown.status_code == 422


async def test_get_one_event(auth_client: AsyncClient) -> None:
    created = (
        await auth_client.post(
            "/api/events", json={"id": new_id(), "kind": "quick_log", "value_text": "hi"}
        )
    ).json()

    response = await auth_client.get(f"/api/events/{created['id']}")

    assert response.json() == created
    assert (await auth_client.get(f"/api/events/{new_id()}")).status_code == 404
