"""Single-user auth: login cookie, bearer token, and nothing left open by accident."""

import time
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from httpx import AsyncClient
from pydantic import ValidationError

from app.auth import SESSION_COOKIE, SESSION_MAX_AGE_SECONDS, make_session, require_auth
from app.config import Settings, get_settings
from app.main import create_app
from tests.conftest import TEST_TOKEN

# Routes reachable without credentials. Anything else must require auth.
PUBLIC_ROUTES = {("GET", "/health"), ("POST", "/api/auth/login")}


async def test_login_sets_a_strict_secure_http_only_cookie(client: AsyncClient) -> None:
    response = await client.post("/api/auth/login", json={"token": TEST_TOKEN})

    assert response.status_code == 204
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    for attribute in ("HttpOnly", "Secure", "SameSite=strict", "Path=/"):
        assert attribute in cookie
    assert f"Max-Age={SESSION_MAX_AGE_SECONDS}" in cookie


async def test_the_session_cookie_authenticates_later_requests(client: AsyncClient) -> None:
    await client.post("/api/auth/login", json={"token": TEST_TOKEN})

    response = await client.get("/api/auth/session")

    assert response.status_code == 200
    assert response.json() == {"authenticated": True}


async def test_login_with_the_wrong_token_is_rejected(client: AsyncClient) -> None:
    response = await client.post("/api/auth/login", json={"token": "nope"})

    assert response.status_code == 401
    assert "set-cookie" not in response.headers


async def test_unauthenticated_requests_get_401(client: AsyncClient) -> None:
    response = await client.get("/api/auth/session")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_bearer_token_authenticates(auth_client: AsyncClient) -> None:
    assert (await auth_client.get("/api/auth/session")).status_code == 200


async def test_wrong_bearer_token_gets_401(client: AsyncClient) -> None:
    response = await client.get("/api/auth/session", headers={"Authorization": "Bearer wrong"})

    assert response.status_code == 401


def _tampered(session: str) -> str:
    """The session with its signature's last hex digit changed. Always a different digit:
    replacing it with a fixed one left the cookie valid whenever it already ended in that
    digit (1 run in 16), which made this test flaky."""
    return session[:-1] + ("1" if session[-1] == "0" else "0")


@pytest.mark.parametrize(
    "cookie",
    [
        "garbage",
        "v1.123.deadbeef",
        "v2." + make_session(get_settings()).split(".", 1)[1],
        _tampered(make_session(get_settings())),
    ],
    ids=["garbage", "bad-signature", "wrong-version", "tampered"],
)
async def test_invalid_session_cookies_get_401(client: AsyncClient, cookie: str) -> None:
    client.cookies.set(SESSION_COOKIE, cookie)

    assert (await client.get("/api/auth/session")).status_code == 401


async def test_expired_session_gets_401(client: AsyncClient) -> None:
    old = time.time() - SESSION_MAX_AGE_SECONDS - 60
    client.cookies.set(SESSION_COOKIE, make_session(get_settings(), now=old))

    assert (await client.get("/api/auth/session")).status_code == 401


async def test_rotating_the_token_signs_sessions_out(client: AsyncClient) -> None:
    other = Settings(database_url="unused", spark_api_token="another-token-" + "y" * 40)
    client.cookies.set(SESSION_COOKIE, make_session(other))

    assert (await client.get("/api/auth/session")).status_code == 401


async def test_health_needs_no_auth(client: AsyncClient) -> None:
    assert (await client.get("/health")).status_code == 200


def _dependencies(dependant: Dependant) -> Iterator[object]:
    for sub in dependant.dependencies:
        yield sub.call
        yield from _dependencies(sub)


def test_every_route_except_the_public_ones_requires_auth(app: FastAPI) -> None:
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue  # /docs and /openapi.json in dev
        for method in route.methods or ():
            if (method, route.path) in PUBLIC_ROUTES:
                continue
            assert require_auth in set(_dependencies(route.dependant)), (
                f"{method} {route.path} is reachable without auth"
            )


def test_short_token_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least 32 characters"):
        Settings(database_url="unused", spark_api_token="short")


def test_blank_token_counts_as_unset() -> None:
    assert Settings(database_url="unused", spark_api_token="").spark_api_token is None


async def test_api_refuses_to_start_without_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SPARK_API_TOKEN", "")
    get_settings.cache_clear()
    try:
        app = create_app()
        with pytest.raises(RuntimeError, match="SPARK_API_TOKEN is not set"):
            async with app.router.lifespan_context(app):
                pass
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
