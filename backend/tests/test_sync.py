"""Sync push and pull (P1-08)."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text

from app.db import get_engine, get_sessionmaker
from app.models import SyncConflict
from tests.api import new_id

T0 = datetime(2026, 10, 20, 8, 0, tzinfo=UTC)


def at(minutes: int) -> str:
    return (T0 + timedelta(minutes=minutes)).isoformat()


def area_row(
    row_id: str | None = None, *, name: str = "Music", minute: int = 0, **fields: Any
) -> dict[str, Any]:
    return {
        "id": row_id or new_id(),
        "name": name,
        "created_at": at(0),
        "updated_at": at(minute),
        "origin_device": "phone",
    } | fields


def change(table: str, row: dict[str, Any]) -> dict[str, Any]:
    return {"table": table, "row": row}


async def push(client: AsyncClient, *changes: dict[str, Any]) -> dict[str, Any]:
    response = await client.post("/api/sync/push", json={"changes": list(changes)})
    assert response.status_code == 200, response.text
    return dict(response.json())


async def pull(client: AsyncClient, cursor: int = 0, limit: int = 1000) -> dict[str, Any]:
    response = await client.get("/api/sync/pull", params={"cursor": cursor, "limit": limit})
    assert response.status_code == 200, response.text
    return dict(response.json())


async def conflicts() -> list[SyncConflict]:
    async with get_sessionmaker()() as session:
        return list((await session.scalars(select(SyncConflict))).all())


# ---------------------------------------------------------------- the ticket's acceptance tests


async def test_duplicate_push_is_a_no_op(auth_client: AsyncClient) -> None:
    area = area_row()
    tracker = {
        "id": new_id(),
        "area_id": area["id"],
        "name": "Guitar",
        "created_at": at(0),
        "updated_at": at(0),
    }
    batch = [change("areas", area), change("trackers", tracker)]

    first = await push(auth_client, *batch)
    before = await pull(auth_client)
    again = await push(auth_client, *batch)
    after = await pull(auth_client)

    assert first["accepted"] == again["accepted"] == [area["id"], tracker["id"]]
    assert again["rejected"] == []
    assert after == before  # same rows, same server_seq: nothing was rewritten
    assert await conflicts() == []


async def test_an_older_edit_loses_and_is_logged(auth_client: AsyncClient) -> None:
    area_id = new_id()
    await push(auth_client, change("areas", area_row(area_id, name="Music & art", minute=10)))

    result = await push(auth_client, change("areas", area_row(area_id, name="Music", minute=5)))

    assert result["accepted"] == [area_id]  # processed: the client can clear it
    stored = (await auth_client.get(f"/api/areas/{area_id}")).json()
    assert stored["name"] == "Music & art"
    [conflict] = await conflicts()
    assert (conflict.table_name, str(conflict.row_id), conflict.resolved_by) == (
        "areas",
        area_id,
        "lww",
    )
    assert conflict.kept is not None and conflict.kept["name"] == "Music & art"
    assert conflict.discarded is not None and conflict.discarded["name"] == "Music"


async def test_a_newer_edit_wins(auth_client: AsyncClient) -> None:
    area_id = new_id()
    await push(auth_client, change("areas", area_row(area_id, name="Music", minute=5)))
    before = (await pull(auth_client))["changes"][0]["row"]

    await push(auth_client, change("areas", area_row(area_id, name="Music & art", minute=10)))

    after = (await pull(auth_client))["changes"][0]["row"]
    assert after["name"] == "Music & art"
    assert after["server_seq"] > before["server_seq"]
    assert await conflicts() == []


async def test_a_tombstone_propagates(auth_client: AsyncClient) -> None:
    area_id = new_id()
    await push(auth_client, change("areas", area_row(area_id, minute=0)))
    cursor = (await pull(auth_client))["cursor"]

    await push(auth_client, change("areas", area_row(area_id, minute=1, deleted_at=at(1))))

    pulled = await pull(auth_client, cursor)
    assert [(c["table"], c["row"]["id"]) for c in pulled["changes"]] == [("areas", area_id)]
    assert pulled["changes"][0]["row"]["deleted_at"] is not None
    assert (await auth_client.get(f"/api/areas/{area_id}")).status_code == 404


async def test_pull_pages_are_complete_and_ordered(auth_client: AsyncClient) -> None:
    areas = [area_row(name=f"Area {i}") for i in range(7)]
    trackers = [
        {"id": new_id(), "area_id": a["id"], "name": "T", "created_at": at(0), "updated_at": at(0)}
        for a in areas
    ]
    notes = [
        {"id": new_id(), "type": "note", "body": f"n{i}", "created_at": at(0), "updated_at": at(0)}
        for i in range(6)
    ]
    await push(
        auth_client,
        *[change("areas", r) for r in areas],
        *[change("trackers", r) for r in trackers],
        *[change("nodes", r) for r in notes],
    )

    seen: list[tuple[str, str, int]] = []
    cursor, pages = 0, 0
    while True:
        page = await pull(auth_client, cursor, limit=6)
        seen += [(c["table"], c["row"]["id"], c["row"]["server_seq"]) for c in page["changes"]]
        assert page["cursor"] >= cursor
        cursor, pages = page["cursor"], pages + 1
        if not page["has_more"]:
            break

    expected = {r["id"] for r in [*areas, *trackers, *notes]}
    assert len(seen) == len(expected) == 20  # every row exactly once
    assert {row_id for _, row_id, _ in seen} == expected
    seqs = [seq for *_, seq in seen]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
    assert pages == 4
    assert (await pull(auth_client, cursor))["changes"] == []


# ---------------------------------------------------------------- push details


async def test_parents_are_applied_before_children_within_a_batch(
    auth_client: AsyncClient,
) -> None:
    area = area_row()
    tracker = {
        "id": new_id(),
        "area_id": area["id"],
        "name": "G",
        "created_at": at(0),
        "updated_at": at(0),
    }
    metric = {
        "id": new_id(),
        "tracker_id": tracker["id"],
        "name": "Minutes",
        "type": "duration",
        "created_at": at(0),
        "updated_at": at(0),
    }
    event = {
        "id": new_id(),
        "kind": "metric_log",
        "metric_id": metric["id"],
        "value_num": 1800,
        "created_at": at(0),
        "updated_at": at(0),
    }

    result = await push(
        auth_client,
        change("events", event),
        change("metrics", metric),
        change("trackers", tracker),
        change("areas", area),
    )

    assert result["rejected"] == []
    assert set(result["accepted"]) == {area["id"], tracker["id"], metric["id"], event["id"]}


async def test_one_bad_change_doesnt_sink_the_batch(auth_client: AsyncClient) -> None:
    good = area_row(name="Good")
    bad_cadence = {
        "id": new_id(),
        "area_id": good["id"],
        "name": "Bad",
        "cadence": "weekly",
        "created_at": at(0),
        "updated_at": at(0),
    }
    orphan = {
        "id": new_id(),
        "area_id": new_id(),
        "name": "Orphan",
        "created_at": at(0),
        "updated_at": at(0),
    }

    result = await push(
        auth_client,
        change("areas", good),
        change("trackers", bad_cadence),
        change("trackers", orphan),
        change("companion_facts", {"id": new_id()}),
        change("areas", {"name": "no id or times"}),
    )

    assert result["accepted"] == [good["id"]]
    reasons = {r["id"]: r["reason"] for r in result["rejected"]}
    assert reasons[bad_cadence["id"]] == "A weekly tracker needs exactly one day."
    assert reasons[orphan["id"]] == "It refers to something that doesn't exist on the laptop."
    assert "companion_facts isn't synced" in " ".join(reasons.values())
    assert len(result["rejected"]) == 4


async def test_a_refused_change_to_a_row_that_already_arrived_doesnt_sink_the_batch(
    auth_client: AsyncClient,
) -> None:
    """Rolling back a refused change's savepoint expires the row it touched, which may have
    arrived earlier in the same batch; the work after the batch (links, forms, jobs) must
    still read it (found in P3-07). A device's outbox sends a row once, but a batch may not
    come from one."""
    # Without `private` (devices always send it) the insert takes the default, and a later
    # change to the row is refused by the database's not-null.
    note = {
        "id": new_id(),
        "type": "note",
        "title": "First",
        "body": "About the first",
        "status": "active",
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }
    refused = note | {"deleted_at": at(5), "updated_at": at(5)}

    result = await push(auth_client, change("nodes", note), change("nodes", refused))

    assert result["accepted"] == [note["id"]]
    assert [(r["id"], r["reason"]) for r in result["rejected"]] == [
        (note["id"], "The database refused it.")
    ]


async def test_a_reference_later_in_the_same_batch_is_retried(auth_client: AsyncClient) -> None:
    area = area_row()
    tracker = {
        "id": new_id(),
        "area_id": area["id"],
        "name": "Sleep",
        "created_at": at(0),
        "updated_at": at(0),
    }
    old = {
        "id": new_id(),
        "tracker_id": tracker["id"],
        "name": "Felt",
        "type": "choice",
        "options": {"choices": ["a", "b"]},
        "created_at": at(0),
        "updated_at": at(2),
        "archived_at": at(2),
    }
    successor = {
        "id": new_id(),
        "tracker_id": tracker["id"],
        "name": "Felt",
        "type": "scale",
        "version": 2,
        "supersedes": old["id"],
        "created_at": at(1),
        "updated_at": at(1),
    }

    # The new version arrives before the metric it supersedes (same table).
    result = await push(
        auth_client,
        change("areas", area),
        change("trackers", tracker),
        change("metrics", successor),
        change("metrics", old),
    )

    assert result["rejected"] == []
    assert set(result["accepted"]) == {area["id"], tracker["id"], old["id"], successor["id"]}


async def test_children_of_a_deleted_parent_are_kept(auth_client: AsyncClient) -> None:
    area = area_row()
    await push(auth_client, change("areas", area))
    await push(auth_client, change("areas", area | {"updated_at": at(5), "deleted_at": at(5)}))

    tracker = {
        "id": new_id(),
        "area_id": area["id"],
        "name": "Made offline",
        "created_at": at(3),
        "updated_at": at(3),
    }
    result = await push(auth_client, change("trackers", tracker))

    assert result["accepted"] == [tracker["id"]]


async def test_metric_type_cannot_change_through_sync(auth_client: AsyncClient) -> None:
    area = area_row()
    tracker = {
        "id": new_id(),
        "area_id": area["id"],
        "name": "Sleep",
        "created_at": at(0),
        "updated_at": at(0),
    }
    metric = {
        "id": new_id(),
        "tracker_id": tracker["id"],
        "name": "Hours",
        "type": "number",
        "created_at": at(0),
        "updated_at": at(0),
    }
    await push(
        auth_client, change("areas", area), change("trackers", tracker), change("metrics", metric)
    )

    result = await push(
        auth_client, change("metrics", metric | {"type": "duration", "updated_at": at(9)})
    )

    assert result["accepted"] == []
    assert "type can't change" in result["rejected"][0]["reason"]


async def test_server_owned_fields_are_ignored(auth_client: AsyncClient) -> None:
    note = {
        "id": new_id(),
        "type": "source",
        "source_url": "https://youtu.be/abc",
        "created_at": at(0),
        "updated_at": at(0),
        "server_seq": 999_999,
        "metadata": {"processed": True, "kind": "paper"},
    }

    await push(auth_client, change("nodes", note))

    row = (await pull(auth_client))["changes"][0]["row"]
    assert row["server_seq"] != 999_999
    assert row["metadata"] == {"processed": False, "kind": "video"}


async def test_events_from_the_phone_get_the_same_value_checks(auth_client: AsyncClient) -> None:
    quick = {
        "id": new_id(),
        "kind": "quick_log",
        "value_text": "slept badly",
        "created_at": at(0),
        "updated_at": at(0),
    }
    empty = {
        "id": new_id(),
        "kind": "quick_log",
        "value_text": " ",
        "created_at": at(0),
        "updated_at": at(0),
    }

    result = await push(auth_client, change("events", quick), change("events", empty))

    assert result["accepted"] == [quick["id"]]
    assert result["rejected"][0]["reason"] == "A quick log needs some text."


async def test_undo_of_an_event_is_a_tombstone(auth_client: AsyncClient) -> None:
    event = {
        "id": new_id(),
        "kind": "quick_log",
        "value_text": "oops",
        "created_at": at(0),
        "updated_at": at(0),
    }
    await push(auth_client, change("events", event))

    result = await push(
        auth_client, change("events", event | {"updated_at": at(1), "deleted_at": at(1)})
    )

    assert result["accepted"] == [event["id"]]
    assert (await auth_client.get(f"/api/events/{event['id']}")).status_code == 404


async def test_same_age_with_different_content_keeps_the_stored_row(
    auth_client: AsyncClient,
) -> None:
    area_id = new_id()
    await push(auth_client, change("areas", area_row(area_id, name="Laptop name", minute=3)))

    await push(auth_client, change("areas", area_row(area_id, name="Phone name", minute=3)))

    assert (await auth_client.get(f"/api/areas/{area_id}")).json()["name"] == "Laptop name"
    assert len(await conflicts()) == 1


async def test_future_timestamps_are_clamped_and_logged(
    auth_client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    future = (datetime.now(UTC) + timedelta(days=3)).isoformat()
    area = area_row(created_at=future, updated_at=future)

    with caplog.at_level(logging.WARNING, logger="app.services.sync"):
        await push(auth_client, change("areas", area))

    stored = (await auth_client.get(f"/api/areas/{area['id']}")).json()
    assert datetime.fromisoformat(stored["updated_at"]) < datetime.now(UTC) + timedelta(minutes=1)
    assert "clock skew" in caplog.text
    assert area["id"] in caplog.text


async def test_slightly_future_timestamps_are_kept(auth_client: AsyncClient) -> None:
    soon = (datetime.now(UTC) + timedelta(hours=2)).replace(microsecond=0)
    area = area_row(created_at=soon.isoformat(), updated_at=soon.isoformat())

    await push(auth_client, change("areas", area))

    stored = (await auth_client.get(f"/api/areas/{area['id']}")).json()
    assert datetime.fromisoformat(stored["updated_at"]) == soon


async def test_batches_are_limited_to_500(auth_client: AsyncClient) -> None:
    changes = [change("areas", area_row()) for _ in range(501)]

    response = await auth_client.post("/api/sync/push", json={"changes": changes})

    assert response.status_code == 422


async def test_pull_starts_after_the_cursor(auth_client: AsyncClient) -> None:
    await push(auth_client, change("areas", area_row(name="Old")))
    cursor = (await pull(auth_client))["cursor"]
    new = area_row(name="New")
    await push(auth_client, change("areas", new))

    page = await pull(auth_client, cursor)

    assert [c["row"]["id"] for c in page["changes"]] == [new["id"]]
    assert page["has_more"] is False


async def test_pull_with_nothing_new_keeps_the_cursor(auth_client: AsyncClient) -> None:
    assert await pull(auth_client, 12345) == {"changes": [], "cursor": 12345, "has_more": False}


# ---------------------------------------------------------------- the cursor gap (migration 0002)


async def test_writers_commit_in_server_seq_order() -> None:
    """A second writer waits for the first to commit, so no row appears below a cursor."""
    engine = get_engine()
    insert = text(
        "INSERT INTO areas (id, name, created_at, updated_at, origin_device)"
        " VALUES (:id, 'A', now(), now(), 'test') RETURNING server_seq"
    )
    async with engine.connect() as first, engine.connect() as second:
        await first.begin()
        first_seq = (await first.execute(insert, {"id": uuid.uuid4()})).scalar_one()

        await second.begin()
        waiting = asyncio.create_task(second.execute(insert, {"id": uuid.uuid4()}))
        await asyncio.sleep(0.5)
        assert not waiting.done(), "the second writer should wait for the first to commit"

        # Meanwhile a reader sees neither row, so its cursor can't move past first_seq.
        async with engine.connect() as reader:
            visible = await reader.scalar(text("SELECT count(*) FROM areas"))
        assert visible == 0

        await first.commit()
        second_seq = (await asyncio.wait_for(waiting, timeout=5)).scalar_one()
        await second.commit()

    assert second_seq > first_seq
    async with engine.connect() as conn:
        assert await conn.scalar(select(func.count()).select_from(text("areas"))) == 2
