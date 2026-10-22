"""Minimal builders for syncable rows in tests."""

import uuid
from datetime import UTC, datetime
from typing import Any

from app.models import Area, Tracker


def syncable(**fields: Any) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "id": uuid.uuid4(),
        "created_at": now,
        "updated_at": now,
        "origin_device": "test",
    } | fields


def area(name: str = "Music", **fields: Any) -> Area:
    return Area(**syncable(name=name, **fields))


def tracker(area_id: uuid.UUID, name: str = "Guitar", **fields: Any) -> Tracker:
    return Tracker(**syncable(area_id=area_id, name=name, **fields))
