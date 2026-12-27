"""Settings API (P1-13): the display name (D-019, D-030), the hours a week for all goals
(P3-03, D-101) and the free window for goals (P3-11, D-098d)."""

import pytest
from httpx import AsyncClient, Response


async def test_display_name_defaults_to_the_seed(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/settings")

    assert response.status_code == 200
    assert response.json() == {
        "display_name": "Shash",
        "goal_week_minutes": None,
        "goal_free_window": None,
        "goal_gap_minutes": 15,
        "calendar_colours": {},
    }


async def test_rename(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"display_name": "  Shashwat  "})

    assert response.json()["display_name"] == "Shashwat"
    assert (await auth_client.get("/api/settings")).json()["display_name"] == "Shashwat"
    await auth_client.patch("/api/settings", json={"display_name": "Shash"})  # restore the seed


@pytest.mark.parametrize("name", ["", "   ", "x" * 41])
async def test_invalid_names(auth_client: AsyncClient, name: str) -> None:
    assert (
        await auth_client.patch("/api/settings", json={"display_name": name})
    ).status_code == 422


async def test_hours_a_week_for_all_goals(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"goal_week_minutes": 480})

    assert response.json() == {
        "display_name": "Shash",
        "goal_week_minutes": 480,
        "goal_free_window": None,
        "goal_gap_minutes": 15,
        "calendar_colours": {},
    }
    assert (await auth_client.get("/api/settings")).json()["goal_week_minutes"] == 480
    # Changing the name leaves the hours alone.
    await auth_client.patch("/api/settings", json={"display_name": "Shash"})
    assert (await auth_client.get("/api/settings")).json()["goal_week_minutes"] == 480


@pytest.mark.parametrize("minutes", [-1, 7 * 24 * 60 + 1, 2.5, "six"])
async def test_invalid_week_hours(auth_client: AsyncClient, minutes: object) -> None:
    assert (
        await auth_client.patch("/api/settings", json={"goal_week_minutes": minutes})
    ).status_code == 422


async def test_unknown_settings_are_refused(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"theme": "dark"})

    assert response.status_code == 422


async def test_settings_need_auth(client: AsyncClient) -> None:
    assert (await client.get("/api/settings")).status_code == 401


WINDOW = {
    "weekdays": {"start": "18:00", "end": "22:00"},
    "weekends": {"start": "10:00", "end": "18:00"},
}


async def test_the_free_window_is_kept_and_cleared(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"goal_free_window": WINDOW})

    assert response.json()["goal_free_window"] == WINDOW
    # other changes leave it alone
    await auth_client.patch("/api/settings", json={"goal_week_minutes": 300})
    assert (await auth_client.get("/api/settings")).json()["goal_free_window"] == WINDOW
    # weekends only
    weekends = {"weekdays": None, "weekends": WINDOW["weekends"]}
    response = await auth_client.patch("/api/settings", json={"goal_free_window": weekends})
    assert response.json()["goal_free_window"] == weekends
    # null clears it, and so does a window with neither
    for cleared in (None, {"weekdays": None, "weekends": None}):
        await auth_client.patch("/api/settings", json={"goal_free_window": WINDOW})
        response = await auth_client.patch("/api/settings", json={"goal_free_window": cleared})
        assert response.json()["goal_free_window"] is None


@pytest.mark.parametrize(
    "stretch",
    [
        {"start": "22:00", "end": "18:00"},  # backwards
        {"start": "18:00", "end": "18:00"},  # empty
        {"start": "7:00", "end": "09:00"},  # not HH:MM
        {"start": "18:00", "end": "24:00"},
        {"start": "18:00"},
    ],
)
async def test_invalid_free_windows(auth_client: AsyncClient, stretch: object) -> None:
    response = await auth_client.patch(
        "/api/settings", json={"goal_free_window": {"weekdays": stretch}}
    )
    assert response.status_code == 422


async def test_the_gap_around_slots_defaults_to_15_and_changes(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"goal_gap_minutes": 0})

    assert response.json()["goal_gap_minutes"] == 0
    await auth_client.patch("/api/settings", json={"goal_week_minutes": 300})
    assert (await auth_client.get("/api/settings")).json()["goal_gap_minutes"] == 0
    await auth_client.patch("/api/settings", json={"goal_gap_minutes": 15})  # back to the default


@pytest.mark.parametrize("minutes", [-5, 121, 7.5, "ten"])
async def test_invalid_gaps(auth_client: AsyncClient, minutes: object) -> None:
    assert (
        await auth_client.patch("/api/settings", json={"goal_gap_minutes": minutes})
    ).status_code == 422


async def test_calendar_colours_are_kept_one_by_one(auth_client: AsyncClient) -> None:
    async def patch(colours: object) -> Response:
        return await auth_client.patch("/api/settings", json={"calendar_colours": colours})

    assert (await patch({"a": "fig", "b": "ochre"})).json()["calendar_colours"] == {
        "a": "fig",
        "b": "ochre",
    }
    assert (await patch({"a": None})).json()["calendar_colours"] == {"b": "ochre"}
    assert (await patch({"b": "red"})).status_code == 422
    await patch({"b": None})
