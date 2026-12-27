"""Tasks API (P1-06): one-off and recurring tasks, completion, Today and "Still open".

Dates: 2026-10-19 is a Monday.
"""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.api import make_area, new_id

MON, TUE, WED, THU, FRI, SAT, SUN = (f"2026-10-{d}" for d in range(19, 26))
NEXT_MON = "2026-10-26"
MWF = "FREQ=WEEKLY;BYDAY=MO,WE,FR"


async def make_task(client: AsyncClient, **fields: Any) -> dict[str, Any]:
    response = await client.post("/api/tasks", json={"id": new_id(), "title": "Task"} | fields)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def today(client: AsyncClient, day: str) -> dict[str, Any]:
    response = await client.get("/api/tasks/today", params={"date": day})
    assert response.status_code == 200, response.text
    return dict(response.json())


def titles(items: list[dict[str, Any]]) -> list[str]:
    return [item["title"] for item in items]


async def complete(client: AsyncClient, task_id: str, **fields: Any) -> Any:
    return await client.post(f"/api/tasks/{task_id}/complete", json={"id": new_id()} | fields)


# ---------------------------------------------------------------- the ticket's acceptance tests


async def test_a_mon_wed_fri_task_appears_on_those_days_only(auth_client: AsyncClient) -> None:
    await make_task(auth_client, title="Practice scales", starts_on=MON, rrule=MWF)

    shown = {
        day: titles((await today(auth_client, day))["today"])
        for day in (MON, TUE, WED, THU, FRI, SAT, SUN, NEXT_MON)
    }

    assert shown == {
        MON: ["Practice scales"],
        TUE: [],
        WED: ["Practice scales"],
        THU: [],
        FRI: ["Practice scales"],
        SAT: [],
        SUN: [],
        NEXT_MON: ["Practice scales"],
    }


async def test_completing_one_occurrence_doesnt_complete_the_others(
    auth_client: AsyncClient,
) -> None:
    task = await make_task(auth_client, title="Practice scales", starts_on=MON, rrule=MWF)

    response = await complete(auth_client, task["id"], occurrence_date=WED)

    assert response.status_code == 201
    event = response.json()
    assert (event["kind"], event["task_id"]) == ("task_done", task["id"])
    assert event["payload"] == {"occurrence_date": WED}

    done = {day: (await today(auth_client, day))["today"][0]["done"] for day in (MON, WED, FRI)}
    assert done == {MON: False, WED: True, FRI: False}
    assert (await auth_client.get(f"/api/tasks/{task['id']}")).json()["status"] == "open"


async def test_an_undone_one_off_from_monday_is_still_open_on_wednesday(
    auth_client: AsyncClient,
) -> None:
    await make_task(auth_client, title="Call the bank", due_date=MON)

    monday = await today(auth_client, MON)
    wednesday = await today(auth_client, WED)

    assert titles(monday["today"]) == ["Call the bank"]
    assert monday["still_open"] == []
    assert wednesday["today"] == []
    assert titles(wednesday["still_open"]) == ["Call the bank"]


# ---------------------------------------------------------------- Today and Still open


async def test_recurring_tasks_never_carry_over(auth_client: AsyncClient) -> None:
    await make_task(auth_client, title="Practice scales", starts_on=MON, rrule=MWF)

    assert (await today(auth_client, THU))["still_open"] == []


async def test_done_one_off_tasks_leave_still_open(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, title="Call the bank", due_date=MON)

    assert (await complete(auth_client, task["id"])).status_code == 201

    assert (await today(auth_client, WED))["still_open"] == []
    monday = (await today(auth_client, MON))["today"]
    assert (titles(monday), monday[0]["done"]) == (["Call the bank"], True)


async def test_today_ignores_future_undated_archived_and_deleted_tasks(
    auth_client: AsyncClient,
) -> None:
    await make_task(auth_client, title="Later", due_date=FRI)
    await make_task(auth_client, title="Someday")
    archived = await make_task(auth_client, title="Archived", due_date=MON)
    deleted = await make_task(auth_client, title="Deleted", due_date=MON)
    await auth_client.patch(f"/api/tasks/{archived['id']}", json={"status": "archived"})
    await auth_client.delete(f"/api/tasks/{deleted['id']}")

    wednesday = await today(auth_client, WED)

    assert wednesday == {"date": WED, "today": [], "still_open": []}


async def test_recurring_tasks_start_on_starts_on(auth_client: AsyncClient) -> None:
    await make_task(auth_client, title="Run", starts_on=WED, rrule="FREQ=DAILY")

    assert titles((await today(auth_client, TUE))["today"]) == []
    assert titles((await today(auth_client, WED))["today"]) == ["Run"]


async def test_today_items_carry_occurrence_dates(auth_client: AsyncClient) -> None:
    await make_task(auth_client, title="Call the bank", due_date=WED)
    await make_task(auth_client, title="Practice scales", starts_on=MON, rrule=MWF)

    items = (await today(auth_client, WED))["today"]

    assert [(i["title"], i["occurrence_date"]) for i in items] == [
        ("Call the bank", None),
        ("Practice scales", WED),
    ]


async def test_today_defaults_to_the_laptops_date(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/tasks/today")

    assert response.status_code == 200
    assert response.json()["date"]


# ---------------------------------------------------------------- completing


async def test_completing_a_one_off_task_twice_is_a_conflict(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, due_date=MON)
    await complete(auth_client, task["id"])

    assert (await complete(auth_client, task["id"])).status_code == 409


async def test_completing_the_same_occurrence_twice_is_a_conflict(
    auth_client: AsyncClient,
) -> None:
    task = await make_task(auth_client, starts_on=MON, rrule=MWF)
    await complete(auth_client, task["id"], occurrence_date=MON)

    assert (await complete(auth_client, task["id"], occurrence_date=MON)).status_code == 409


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({}, "Completing a repeating task needs the occurrence_date it was done for."),
        ({"occurrence_date": TUE}, "“Task” doesn't repeat on 2026-10-20."),
        ({"occurrence_date": "2026-10-12"}, "“Task” doesn't repeat on 2026-10-12."),
    ],
)
async def test_invalid_occurrences_are_rejected(
    auth_client: AsyncClient, fields: dict[str, Any], message: str
) -> None:
    task = await make_task(auth_client, starts_on=MON, rrule=MWF)

    response = await complete(auth_client, task["id"], **fields)

    assert response.status_code == 422
    assert response.json()["detail"] == message


async def test_one_off_tasks_take_no_occurrence_date(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, due_date=MON)

    response = await complete(auth_client, task["id"], occurrence_date=MON)

    assert response.status_code == 422


async def test_task_done_can_also_be_posted_as_an_event(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, starts_on=MON, rrule=MWF)
    body = {"id": new_id(), "kind": "task_done", "task_id": task["id"]}

    ok = await auth_client.post("/api/events", json=body | {"payload": {"occurrence_date": FRI}})
    bad = await auth_client.post(
        "/api/events", json=body | {"id": new_id(), "payload": {"occurrence_date": SAT}}
    )

    assert ok.status_code == 201
    assert bad.status_code == 422
    assert (await today(auth_client, FRI))["today"][0]["done"] is True


# ---------------------------------------------------------------- create, edit, delete


@pytest.mark.parametrize(
    "fields",
    [
        {"rrule": MWF},  # no starts_on
        {"starts_on": MON},  # no rrule
        {"starts_on": MON, "rrule": MWF, "due_date": MON},
        {"starts_on": MON, "rrule": "FREQ=HOURLY"},
        {"starts_on": MON, "rrule": "FREQ=DAILY;BYHOUR=9"},
        {"starts_on": MON, "rrule": "DTSTART:20261019\nRRULE:FREQ=DAILY"},
        {"starts_on": MON, "rrule": "FREQ=WEEKLY;BYDAY=XX"},
        {"starts_on": MON, "rrule": "every monday"},
        {"area_id": "00000000-0000-0000-0000-000000000000"},
        {"goal_id": "00000000-0000-0000-0000-000000000000"},
        {"est_minutes": -5},
    ],
)
async def test_invalid_tasks_are_rejected(auth_client: AsyncClient, fields: dict[str, Any]) -> None:
    response = await auth_client.post("/api/tasks", json={"id": new_id(), "title": "T"} | fields)

    assert response.status_code == 422, response.text


async def test_rrule_is_normalised(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, starts_on=MON, rrule="rrule:freq=weekly;byday=mo")

    assert task["rrule"] == "FREQ=WEEKLY;BYDAY=MO"


async def test_create_with_area_and_estimate(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client)

    task = await make_task(auth_client, area_id=area["id"], est_minutes=20, due_date=MON)

    assert (task["area_id"], task["est_minutes"], task["status"]) == (area["id"], 20, "open")
    listed = (await auth_client.get("/api/tasks", params={"area_id": area["id"]})).json()
    assert [t["id"] for t in listed] == [task["id"]]


async def test_rename_and_reschedule(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, title="Call the bank", due_date=MON)
    path = f"/api/tasks/{task['id']}"

    response = await auth_client.patch(path, json={"title": "Call the bank again", "due_date": THU})

    assert response.status_code == 200
    assert (response.json()["title"], response.json()["due_date"]) == ("Call the bank again", THU)


async def test_turn_a_one_off_into_a_repeating_task_and_back(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, due_date=MON)
    path = f"/api/tasks/{task['id']}"

    half = await auth_client.patch(path, json={"rrule": MWF})
    repeating = await auth_client.patch(
        path, json={"rrule": MWF, "starts_on": MON, "due_date": None}
    )
    back = await auth_client.patch(path, json={"rrule": None, "starts_on": None, "due_date": TUE})

    assert half.status_code == 422
    assert (repeating.json()["rrule"], repeating.json()["starts_on"]) == (MWF, MON)
    assert (back.json()["rrule"], back.json()["starts_on"], back.json()["due_date"]) == (
        None,
        None,
        TUE,
    )


async def test_reopening_a_done_task(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, due_date=MON)
    await complete(auth_client, task["id"])

    reopened = await auth_client.patch(f"/api/tasks/{task['id']}", json={"status": "open"})

    assert reopened.json()["status"] == "open"
    assert titles((await today(auth_client, WED))["still_open"]) == ["Task"]


async def test_delete_is_a_tombstone(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client)
    path = f"/api/tasks/{task['id']}"

    assert (await auth_client.delete(path)).status_code == 204
    assert (await auth_client.get(path)).status_code == 404
    assert (await auth_client.get("/api/tasks")).json() == []


async def test_list_by_status(auth_client: AsyncClient) -> None:
    open_task = await make_task(auth_client, title="Open", due_date=MON)
    done_task = await make_task(auth_client, title="Done", due_date=MON)
    await complete(auth_client, done_task["id"])

    open_ids = [t["id"] for t in (await auth_client.get("/api/tasks?status=open")).json()]
    done_ids = [t["id"] for t in (await auth_client.get("/api/tasks?status=done")).json()]

    assert (open_ids, done_ids) == ([open_task["id"]], [done_task["id"]])


# ---------------------------------------------------------------- one-day changes (P3-14, D-114)


def change(
    day: str | None = None, at: str | None = None, minutes: int | None = None
) -> dict[str, Any]:
    return {"skip": day is None, "day": day, "start_time": at, "est_minutes": minutes}


async def test_a_moved_occurrence_shows_where_it_went_and_is_done_there(
    auth_client: AsyncClient,
) -> None:
    changes = {MON: change(WED, "07:30", 20), FRI: change()}
    task = await make_task(
        auth_client, starts_on=MON, rrule=MWF, start_time="18:00", exceptions=changes
    )
    assert task["exceptions"] == changes
    assert (await today(auth_client, MON))["today"] == []
    assert (await today(auth_client, FRI))["today"] == []

    assert (await complete(auth_client, task["id"], occurrence_date=MON)).status_code == 201
    shown = [
        (t["occurrence_date"], t["start_time"], t["est_minutes"], t["done"])
        for t in (await today(auth_client, WED))["today"]
    ]
    assert shown == [(WED, "18:00:00", None, False), (MON, "07:30:00", 20, True)]


async def test_exceptions_are_edited_and_go_with_the_rule(auth_client: AsyncClient) -> None:
    task = await make_task(auth_client, starts_on=MON, rrule=MWF)
    url = f"/api/tasks/{task['id']}"
    changed = await auth_client.patch(url, json={"exceptions": {MON: change(TUE)}})
    assert changed.json()["exceptions"] == {MON: change(TUE)}
    renamed = await auth_client.patch(url, json={"title": "Scales"})
    assert renamed.json()["exceptions"] == {MON: change(TUE)}
    once = await auth_client.patch(url, json={"rrule": None, "starts_on": None, "due_date": MON})
    assert (once.status_code, once.json()["exceptions"]) == (200, None)


@pytest.mark.parametrize(
    "exceptions",
    [
        {MON: {"skip": False}},
        {MON: change() | {"start_time": "18:00"}},
        {"monday": change()},
        {"2026-02-30": change()},
        {MON: change(TUE, "25:00")},
        {MON: change(TUE) | {"note": "x"}},
    ],
)
async def test_invalid_exceptions_are_refused(
    auth_client: AsyncClient, exceptions: dict[str, Any]
) -> None:
    body = {"id": new_id(), "title": "T", "starts_on": MON, "rrule": MWF, "exceptions": exceptions}
    assert (await auth_client.post("/api/tasks", json=body)).status_code == 422
