"""Serving the built PWA from the API (P1-19, D-057)."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app
from tests.conftest import TEST_TOKEN


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    (tmp_path / "assets").mkdir()
    (tmp_path / "icons").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>Spark</title>", encoding="utf-8")
    (tmp_path / "sw.js").write_text("// worker", encoding="utf-8")
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "icons" / "icon-192.png").write_bytes(b"\x89PNG")
    (tmp_path.parent / "secret.txt").write_text("outside", encoding="utf-8")
    return tmp_path


@pytest.fixture
async def web(dist: Path) -> AsyncIterator[AsyncClient]:
    app = create_app(pwa_dist=dist)
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="https://test",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        follow_redirects=False,
    ) as client:
        yield client


@pytest.mark.parametrize(
    "path", ["/", "/settings", "/history/0190f0e0-0000-7000-8000-000000000000"]
)
async def test_app_routes_get_the_shell(web: AsyncClient, path: str) -> None:
    response = await web.get(path)

    assert response.status_code == 200
    assert "<title>Spark</title>" in response.text
    assert response.headers["cache-control"] == "no-cache"


async def test_hashed_assets_are_cached_and_the_worker_is_not(web: AsyncClient) -> None:
    asset = await web.get("/assets/index-abc123.js")
    worker = await web.get("/sw.js")
    icon = await web.get("/icons/icon-192.png")

    assert asset.status_code == worker.status_code == icon.status_code == 200
    assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert worker.headers["cache-control"] == "no-cache"
    assert icon.headers["cache-control"] == "no-cache"


async def test_the_api_still_wins(web: AsyncClient) -> None:
    assert (await web.get("/health")).json()["status"] == "ok"
    assert (await web.get("/api/settings")).json() == {"display_name": "Shash"}
    assert (await web.get("/api/nope")).status_code == 404  # never the shell


@pytest.mark.parametrize("path", ["/missing.js", "/assets/gone-123.css", "/..%2Fsecret.txt"])
async def test_missing_files_are_404_and_nothing_escapes(web: AsyncClient, path: str) -> None:
    response = await web.get(path)

    assert response.status_code == 404
    assert "outside" not in response.text


async def test_a_share_before_the_worker_lands_on_the_app(web: AsyncClient) -> None:
    response = await web.post("/share-target", data={"url": "https://example.org"})

    assert response.status_code == 303
    assert response.headers["location"] == "/"


def test_refuses_to_start_without_a_build(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="just build-web"):
        create_app(pwa_dist=tmp_path)
