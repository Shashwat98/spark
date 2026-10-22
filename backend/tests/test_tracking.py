"""Tracking structure API (P1-04): areas, trackers, metrics, versioning and validation."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient


def new_id() -> str:
    return str(uuid.uuid4())


async def make_area(client: AsyncClient, **fields: Any) -> dict[str, Any]:
    response = await client.post("/api/areas", json={"id": new_id(), "name": "Music"} | fields)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def make_tracker(client: AsyncClient, area_id: str, **fields: Any) -> dict[str, Any]:
    body = {"id": new_id(), "area_id": area_id, "name": "Guitar"} | fields
    response = await client.post("/api/trackers", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def make_metric(client: AsyncClient, tracker_id: str, **fields: Any) -> dict[str, Any]:
    body = {"id": new_id(), "tracker_id": tracker_id, "name": "Practice", "type": "duration"}
    response = await client.post("/api/metrics", json=body | fields)
    assert response.status_code == 201, response.text
    return dict(response.json())


@pytest.fixture
async def tracker(auth_client: AsyncClient) -> dict[str, Any]:
    area = await make_area(auth_client)
    return await make_tracker(auth_client, area["id"])


# ---------------------------------------------------------------- areas


async def test_create_area_keeps_the_client_id(auth_client: AsyncClient) -> None:
    area_id = new_id()
    response = await auth_client.post("/api/areas", json={"id": area_id, "name": " Music "})

    assert response.status_code == 201
    area = response.json()
    assert area["id"] == area_id
    assert area["name"] == "Music"
    assert area["gamified"] is True
    assert area["origin_device"] == "web"
    assert area["server_seq"] > 0
    assert area["created_at"] == area["updated_at"]


async def test_create_with_an_existing_id_is_a_conflict(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)

    response = await auth_client.post("/api/areas", json={"id": area["id"], "name": "Again"})

    assert response.status_code == 409


async def test_rename_area(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)

    response = await auth_client.patch(f"/api/areas/{area['id']}", json={"name": "Music & art"})

    assert response.status_code == 200
    renamed = response.json()
    assert renamed["name"] == "Music & art"
    assert renamed["server_seq"] > area["server_seq"]
    assert renamed["updated_at"] > area["updated_at"]


async def test_name_cannot_be_cleared(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)

    response = await auth_client.patch(f"/api/areas/{area['id']}", json={"name": None})

    assert response.status_code == 422


async def test_archived_areas_are_hidden_unless_asked_for(auth_client: AsyncClient) -> None:
    kept = await make_area(auth_client, name="Health")
    archived = await make_area(auth_client, name="Old")
    await auth_client.patch(
        f"/api/areas/{archived['id']}", json={"archived_at": "2026-10-22T10:00:00Z"}
    )

    default = (await auth_client.get("/api/areas")).json()
    everything = (await auth_client.get("/api/areas?include_archived=true")).json()

    assert [a["id"] for a in default] == [kept["id"]]
    assert {a["id"] for a in everything} == {kept["id"], archived["id"]}


async def test_unarchive_by_clearing_archived_at(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)
    path = f"/api/areas/{area['id']}"
    await auth_client.patch(path, json={"archived_at": "2026-10-22T10:00:00Z"})

    response = await auth_client.patch(path, json={"archived_at": None})

    assert response.json()["archived_at"] is None


async def test_delete_area_is_a_tombstone(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)
    path = f"/api/areas/{area['id']}"

    assert (await auth_client.delete(path)).status_code == 204
    assert (await auth_client.get(path)).status_code == 404
    assert (await auth_client.get("/api/areas?include_archived=true")).json() == []
    assert (await auth_client.delete(path)).status_code == 404


async def test_areas_are_listed_in_sort_order(auth_client: AsyncClient) -> None:
    second = await make_area(auth_client, name="B", sort_order=2)
    unsorted = await make_area(auth_client, name="C")
    first = await make_area(auth_client, name="A", sort_order=1)

    names = [a["id"] for a in (await auth_client.get("/api/areas")).json()]

    assert names == [first["id"], second["id"], unsorted["id"]]


# ---------------------------------------------------------------- trackers


async def test_tracker_defaults_to_daily(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)

    tracker = await make_tracker(auth_client, area["id"])

    assert tracker["cadence"] == "daily"
    assert tracker["cadence_days"] is None


async def test_tracker_needs_an_existing_area(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/trackers", json={"id": new_id(), "area_id": new_id(), "name": "Guitar"}
    )

    assert response.status_code == 422
    assert "Area" in response.json()["detail"]


@pytest.mark.parametrize(
    ("cadence", "days", "stored"),
    [
        ("weekly", [3], [3]),
        ("days", [5, 1, 1], [1, 5]),
        ("whenever", None, None),
    ],
)
async def test_valid_cadences(
    auth_client: AsyncClient, cadence: str, days: list[int] | None, stored: list[int] | None
) -> None:
    area = await make_area(auth_client)

    tracker = await make_tracker(auth_client, area["id"], cadence=cadence, cadence_days=days)

    assert tracker["cadence"] == cadence
    assert tracker["cadence_days"] == stored


@pytest.mark.parametrize(
    ("cadence", "days"),
    [
        ("weekly", None),
        ("weekly", [1, 2]),
        ("days", []),
        ("daily", [1]),
        ("whenever", [7]),
        ("days", [0, 8]),
        ("monthly", None),
    ],
)
async def test_invalid_cadences_are_rejected(
    auth_client: AsyncClient, cadence: str, days: list[int] | None
) -> None:
    area = await make_area(auth_client)

    response = await auth_client.post(
        "/api/trackers",
        json={
            "id": new_id(),
            "area_id": area["id"],
            "name": "Guitar",
            "cadence": cadence,
            "cadence_days": days,
        },
    )

    assert response.status_code == 422


async def test_switching_to_daily_clears_the_days(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)
    tracker = await make_tracker(auth_client, area["id"], cadence="days", cadence_days=[1, 3])

    response = await auth_client.patch(f"/api/trackers/{tracker['id']}", json={"cadence": "daily"})

    assert response.status_code == 200
    assert response.json()["cadence_days"] is None


async def test_switching_to_weekly_needs_a_day(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)
    tracker = await make_tracker(auth_client, area["id"])
    path = f"/api/trackers/{tracker['id']}"

    assert (await auth_client.patch(path, json={"cadence": "weekly"})).status_code == 422
    ok = await auth_client.patch(path, json={"cadence": "weekly", "cadence_days": [6]})
    assert ok.json()["cadence_days"] == [6]


async def test_changing_only_the_days(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)
    tracker = await make_tracker(auth_client, area["id"], cadence="days", cadence_days=[1])

    response = await auth_client.patch(
        f"/api/trackers/{tracker['id']}", json={"cadence_days": [2, 4]}
    )

    assert response.json()["cadence_days"] == [2, 4]


async def test_trackers_filter_by_area_and_archive(auth_client: AsyncClient) -> None:
    music = await make_area(auth_client, name="Music")
    health = await make_area(auth_client, name="Health")
    guitar = await make_tracker(auth_client, music["id"], name="Guitar")
    await make_tracker(auth_client, health["id"], name="Sleep")
    old = await make_tracker(auth_client, music["id"], name="Piano")
    await auth_client.patch(
        f"/api/trackers/{old['id']}", json={"archived_at": "2026-10-22T10:00:00Z"}
    )

    listed = (await auth_client.get(f"/api/trackers?area_id={music['id']}")).json()

    assert [t["id"] for t in listed] == [guitar["id"]]


async def test_move_tracker_to_another_area(auth_client: AsyncClient) -> None:
    music = await make_area(auth_client, name="Music")
    learning = await make_area(auth_client, name="Learning")
    tracker = await make_tracker(auth_client, music["id"])
    path = f"/api/trackers/{tracker['id']}"

    assert (await auth_client.patch(path, json={"area_id": new_id()})).status_code == 422
    moved = await auth_client.patch(path, json={"area_id": learning["id"]})
    assert moved.json()["area_id"] == learning["id"]


# ---------------------------------------------------------------- metrics


@pytest.mark.parametrize(
    ("metric_type", "fields", "stored_options"),
    [
        (
            "number",
            {"unit": "h", "options": {"step": 0.5}, "target": {"value": 7.5, "per": "day"}},
            {"step": 0.5},
        ),
        ("duration", {"options": {"quick_minutes": [15, 30, 45]}}, {"quick_minutes": [15, 30, 45]}),
        (
            "scale",
            {"options": {"labels": {"1": "drained", "5": "great"}}},
            {"labels": {"1": "drained", "5": "great"}},
        ),
        (
            "choice",
            {"options": {"choices": ["rice", "roti", "none"]}},
            {"choices": ["rice", "roti", "none"]},
        ),
        ("boolean", {}, None),
        ("text", {}, None),
        ("scale", {"options": {}}, None),
    ],
)
async def test_valid_metric_configs(
    auth_client: AsyncClient,
    tracker: dict[str, Any],
    metric_type: str,
    fields: dict[str, Any],
    stored_options: dict[str, Any] | None,
) -> None:
    metric = await make_metric(auth_client, tracker["id"], type=metric_type, **fields)

    assert metric["type"] == metric_type
    assert metric["options"] == stored_options
    assert metric["version"] == 1
    assert metric["supersedes"] is None


async def test_target_is_normalised(auth_client: AsyncClient, tracker: dict[str, Any]) -> None:
    metric = await make_metric(
        auth_client, tracker["id"], type="duration", target={"value": 1200, "per": "day"}
    )

    assert metric["target"] == {"value": 1200, "per": "day", "direction": "at_least"}


@pytest.mark.parametrize(
    ("metric_type", "fields"),
    [
        ("choice", {}),
        ("choice", {"options": {"choices": ["only one"]}}),
        ("choice", {"options": {"choices": ["a", "b", "c", "d", "e", "f", "g"]}}),
        ("choice", {"options": {"choices": ["Rice", "rice"]}}),
        ("scale", {"options": {"labels": {"3": "middle"}}}),
        ("scale", {"target": {"value": 4, "per": "day"}}),
        ("boolean", {"options": {"step": 1}}),
        ("text", {"unit": "words"}),
        ("duration", {"unit": "min"}),
        ("number", {"options": {"stride": 2}}),
        ("number", {"options": {"step": -1}}),
        ("number", {"target": {"value": 5, "per": "month"}}),
        ("number", {"target": {"value": 0, "per": "day"}}),
        ("percent", {}),
    ],
)
async def test_invalid_metric_configs_are_rejected(
    auth_client: AsyncClient,
    tracker: dict[str, Any],
    metric_type: str,
    fields: dict[str, Any],
) -> None:
    body = {"id": new_id(), "tracker_id": tracker["id"], "name": "M", "type": metric_type}

    response = await auth_client.post("/api/metrics", json=body | fields)

    assert response.status_code == 422, response.text


async def test_metric_needs_an_existing_tracker(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/metrics",
        json={"id": new_id(), "tracker_id": new_id(), "name": "M", "type": "boolean"},
    )

    assert response.status_code == 422


async def test_rename_and_reconfigure_metric(
    auth_client: AsyncClient, tracker: dict[str, Any]
) -> None:
    metric = await make_metric(
        auth_client, tracker["id"], type="choice", options={"choices": ["rice", "roti"]}
    )
    path = f"/api/metrics/{metric['id']}"

    renamed = await auth_client.patch(path, json={"name": "Lunch"})
    rechoiced = await auth_client.patch(
        path, json={"options": {"choices": ["rice", "roti", "dal"]}}
    )
    broken = await auth_client.patch(path, json={"options": {"choices": ["rice"]}})

    assert renamed.json()["name"] == "Lunch"
    assert rechoiced.json()["options"] == {"choices": ["rice", "roti", "dal"]}
    assert broken.status_code == 422


async def test_changing_a_metric_type_is_refused_with_a_hint(
    auth_client: AsyncClient, tracker: dict[str, Any]
) -> None:
    metric = await make_metric(auth_client, tracker["id"], type="number")
    path = f"/api/metrics/{metric['id']}"

    response = await auth_client.patch(path, json={"type": "duration"})

    assert response.status_code == 409
    assert f"/api/metrics/{metric['id']}/new-version" in response.json()["detail"]
    assert (await auth_client.get(path)).json()["type"] == "number"


async def test_sending_the_same_type_is_fine(
    auth_client: AsyncClient, tracker: dict[str, Any]
) -> None:
    metric = await make_metric(auth_client, tracker["id"], type="number")

    response = await auth_client.patch(
        f"/api/metrics/{metric['id']}", json={"type": "number", "name": "Pages"}
    )

    assert response.status_code == 200


async def test_metrics_cannot_be_deleted(auth_client: AsyncClient, tracker: dict[str, Any]) -> None:
    metric = await make_metric(auth_client, tracker["id"])

    response = await auth_client.delete(f"/api/metrics/{metric['id']}")

    assert response.status_code == 405
    assert (await auth_client.get(f"/api/metrics/{metric['id']}")).status_code == 200


async def test_archive_metric(auth_client: AsyncClient, tracker: dict[str, Any]) -> None:
    metric = await make_metric(auth_client, tracker["id"])

    await auth_client.patch(
        f"/api/metrics/{metric['id']}", json={"archived_at": "2026-10-22T10:00:00Z"}
    )

    assert (await auth_client.get(f"/api/metrics?tracker_id={tracker['id']}")).json() == []


async def test_version_chain(auth_client: AsyncClient, tracker: dict[str, Any]) -> None:
    v1 = await make_metric(auth_client, tracker["id"], name="Sleep", type="number", unit="h")

    v2_response = await auth_client.post(
        f"/api/metrics/{v1['id']}/new-version", json={"id": new_id(), "type": "duration"}
    )
    v2 = v2_response.json()
    v3_response = await auth_client.post(
        f"/api/metrics/{v2['id']}/new-version",
        json={"id": new_id(), "type": "scale", "name": "Sleep quality"},
    )
    v3 = v3_response.json()

    assert v2_response.status_code == v3_response.status_code == 201
    assert (v2["version"], v2["supersedes"], v2["name"]) == (2, v1["id"], "Sleep")
    assert (v3["version"], v3["supersedes"], v3["name"]) == (3, v2["id"], "Sleep quality")
    assert v2["tracker_id"] == v3["tracker_id"] == tracker["id"]

    old1 = (await auth_client.get(f"/api/metrics/{v1['id']}")).json()
    old2 = (await auth_client.get(f"/api/metrics/{v2['id']}")).json()
    assert old1["archived_at"] is not None
    assert old2["archived_at"] is not None
    assert v3["archived_at"] is None
    assert old1["type"] == "number"  # the old version keeps its type, so history stays readable

    for member in (v1, v2, v3):
        chain = (await auth_client.get(f"/api/metrics/{member['id']}/versions")).json()
        assert [m["id"] for m in chain] == [v1["id"], v2["id"], v3["id"]]

    live = (await auth_client.get(f"/api/metrics?tracker_id={tracker['id']}")).json()
    assert [m["id"] for m in live] == [v3["id"]]


async def test_a_metric_can_only_be_versioned_once(
    auth_client: AsyncClient, tracker: dict[str, Any]
) -> None:
    v1 = await make_metric(auth_client, tracker["id"], type="number")
    path = f"/api/metrics/{v1['id']}/new-version"
    await auth_client.post(path, json={"id": new_id(), "type": "duration"})

    response = await auth_client.post(path, json={"id": new_id(), "type": "scale"})

    assert response.status_code == 409


async def test_new_version_validates_its_config(
    auth_client: AsyncClient, tracker: dict[str, Any]
) -> None:
    v1 = await make_metric(auth_client, tracker["id"], type="number")

    response = await auth_client.post(
        f"/api/metrics/{v1['id']}/new-version", json={"id": new_id(), "type": "choice"}
    )

    assert response.status_code == 422
    assert (await auth_client.get(f"/api/metrics/{v1['id']}")).json()["archived_at"] is None
