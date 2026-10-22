"""Settings API (P1-13): the display name (D-019, D-030)."""

import pytest
from httpx import AsyncClient


async def test_display_name_defaults_to_the_seed(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/settings")

    assert response.status_code == 200
    assert response.json() == {"display_name": "Shash"}


async def test_rename(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"display_name": "  Shashwat  "})

    assert response.json() == {"display_name": "Shashwat"}
    assert (await auth_client.get("/api/settings")).json() == {"display_name": "Shashwat"}
    await auth_client.patch("/api/settings", json={"display_name": "Shash"})  # restore the seed


@pytest.mark.parametrize("name", ["", "   ", "x" * 41])
async def test_invalid_names(auth_client: AsyncClient, name: str) -> None:
    assert (
        await auth_client.patch("/api/settings", json={"display_name": name})
    ).status_code == 422


async def test_unknown_settings_are_refused(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/settings", json={"theme": "dark"})

    assert response.status_code == 422


async def test_settings_need_auth(client: AsyncClient) -> None:
    assert (await client.get("/api/settings")).status_code == 401
