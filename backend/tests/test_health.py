from fastapi import FastAPI
from httpx import AsyncClient

from app.api.health import get_db_ping


async def test_health_reports_db_ok(client: AsyncClient) -> None:
    # Needs Postgres running (docker compose up -d db; CI uses a service container).
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


async def test_health_reports_db_down_without_failing(app: FastAPI, client: AsyncClient) -> None:
    async def db_unreachable() -> bool:
        return False

    app.dependency_overrides[get_db_ping] = lambda: db_unreachable

    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "down"}
