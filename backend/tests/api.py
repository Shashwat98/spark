"""Helpers that create rows through the API, for API tests."""

import uuid
from typing import Any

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
