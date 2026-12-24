"""Google Calendar: connect (P3-10, D-097, D-108), against a fake Google behind
`httpx.MockTransport`. Connect, the calendars and Spark's own, a refresh, the 7-day expiry of
Testing mode parking calmly, Google out of reach, and Disconnect revoking."""

import base64
import hashlib
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from httpx import AsyncClient
from pydantic import SecretStr

from app.config import get_settings
from app.db import get_sessionmaker
from app.models import GoogleAuth
from app.services import google_calendar as google

LAPTOP = "http://127.0.0.1:5173/settings"
ACCOUNT = "owner@example.com"


class FakeGoogle:
    """Google's token, revoke and Calendar endpoints, as much as Spark uses them."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.challenge: str | None = None
        self.calendars: list[dict[str, Any]] = [
            {"id": ACCOUNT, "summary": ACCOUNT, "primary": True, "accessRole": "owner"},
            {
                "id": "test@group.calendar.google.com",
                "summary": "Spark test",
                "accessRole": "owner",
            },
            {"id": "en.indian#holiday", "summary": "Holidays", "accessRole": "reader"},
        ]
        self.refresh: str = "ok"  # ok, invalid_grant, down
        self.scope = google.SCOPE
        self.down = False
        self.issued = 0

    def token(self, form: dict[str, str]) -> httpx.Response:
        if form["grant_type"] == "authorization_code":
            verifier = form["code_verifier"]
            digest = hashlib.sha256(verifier.encode()).digest()
            assert base64.urlsafe_b64encode(digest).rstrip(b"=").decode() == self.challenge
            assert form["code"] == "the-code" and form["client_secret"] == "secret"
            return httpx.Response(
                200,
                json={
                    "access_token": "access-1",
                    "expires_in": 3599,
                    "refresh_token": "refresh-1",
                    "scope": self.scope,
                    "token_type": "Bearer",
                },
            )
        assert form["grant_type"] == "refresh_token" and form["refresh_token"] == "refresh-1"
        if self.refresh == "invalid_grant":
            return httpx.Response(
                400, json={"error": "invalid_grant", "error_description": "Token has been expired"}
            )
        self.issued += 1
        return httpx.Response(
            200, json={"access_token": f"access-r{self.issued}", "expires_in": 3599}
        )

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("no network", request=request)
        url = str(request.url)
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        if url == google.TOKEN_URL:
            return self.token(form)
        if url == google.REVOKE_URL:
            return httpx.Response(200)
        assert request.headers["Authorization"].startswith("Bearer access-")
        if request.url.path == "/calendar/v3/users/me/calendarList":
            return httpx.Response(200, json={"items": self.calendars})
        if request.url.path == "/calendar/v3/calendars" and request.method == "POST":
            body = json.loads(request.content)
            made = {"id": "spark@group.calendar.google.com", "summary": body["summary"]}
            self.calendars.append(made | {"accessRole": "owner"})
            return httpx.Response(200, json=made)
        return httpx.Response(404)


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeGoogle]:
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "client.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "google_client_secret", SecretStr("secret"))
    fake = FakeGoogle()
    google.use_transport(httpx.MockTransport(fake))
    yield fake
    google.use_transport(None)


async def connect(auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle) -> str:
    """Connect as the laptop's browser does; returns where the browser lands."""
    response = await auth_client.get("/api/calendar/connect", params={"return_to": LAPTOP})
    assert response.status_code == 302
    consent = urlsplit(response.headers["location"])
    query = {k: v[0] for k, v in parse_qs(consent.query).items()}
    assert f"{consent.scheme}://{consent.netloc}{consent.path}" == google.AUTH_URL
    assert query["scope"] == google.SCOPE  # the calendar scope only
    assert (
        query["redirect_uri"] == f"http://127.0.0.1:{get_settings().api_port}/api/calendar/callback"
    )
    assert query["code_challenge_method"] == "S256" and query["access_type"] == "offline"
    fake.challenge = query["code_challenge"]
    # Google sends the browser back: no Spark token, only the state Spark gave out
    back = await client.get(
        "/api/calendar/callback", params={"state": query["state"], "code": "the-code"}
    )
    assert back.status_code == 302
    return back.headers["location"]


async def test_connect_lists_the_calendars_and_makes_sparks_own(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    assert (await auth_client.get("/api/calendar")).json()["state"] == "not_connected"

    assert await connect(auth_client, client, fake) == f"{LAPTOP}?calendar=connected"

    state = (await auth_client.get("/api/calendar")).json()
    assert state["state"] == "connected" and state["account"] == ACCOUNT
    assert state["problem"] is None and state["last_synced_at"] is None
    names = [(c["name"], c["read"], c["is_spark"]) for c in state["calendars"]]
    assert names == [
        ("Holidays", False, False),
        (ACCOUNT, False, False),
        ("Spark test", False, False),
        ("Spark", False, True),  # made, since the account had none
    ]
    made = [r for r in fake.requests if r.method == "POST" and r.url.path.endswith("/calendars")]
    assert [json.loads(r.content) for r in made] == [{"summary": "Spark"}]  # its name only


async def test_an_owned_spark_calendar_is_found_not_made(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    fake.calendars += [
        {"id": "shared-spark", "summary": "Spark", "accessRole": "reader"},  # someone else's
        {"id": "mine-spark", "summary": "Spark", "accessRole": "owner"},
    ]
    await connect(auth_client, client, fake)

    calendars = (await auth_client.get("/api/calendar")).json()["calendars"]
    assert [c["id"] for c in calendars if c["is_spark"]] == ["mine-spark"]
    assert not any(r.method == "POST" and r.url.path.endswith("/calendars") for r in fake.requests)


async def test_the_calendars_to_read_are_chosen(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    await connect(auth_client, client, fake)

    response = await auth_client.patch(
        "/api/calendar/calendars",
        json={
            "read": {
                "test@group.calendar.google.com": True,
                "spark@group.calendar.google.com": True,
            }
        },
    )

    read = {c["name"]: c["read"] for c in response.json()["calendars"]}
    assert read["Spark test"] is True and read["Spark"] is False  # Spark's own isn't a choice
    # the choice survives a fresh look at Google's list
    again = (await auth_client.get("/api/calendar/calendars")).json()["calendars"]
    assert {c["name"]: c["read"] for c in again}["Spark test"] is True


async def test_a_stale_access_token_is_refreshed(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    await connect(auth_client, client, fake)
    async with get_sessionmaker()() as s, s.begin():
        row = await s.get(GoogleAuth, 1)
        assert row is not None
        row.access_expires_at = datetime.now(UTC) - timedelta(minutes=1)

    await auth_client.get("/api/calendar/calendars")

    async with get_sessionmaker()() as s:
        row = await s.get(GoogleAuth, 1)
        assert row is not None and row.access_token == "access-r1"
    listed = [r for r in fake.requests if r.url.path.endswith("/calendarList")]
    assert listed[-1].headers["Authorization"] == "Bearer access-r1"


async def test_an_expired_sign_in_parks_calmly_until_connect(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    """Testing mode: Google ends the sign-in after 7 days."""
    await connect(auth_client, client, fake)
    async with get_sessionmaker()() as s, s.begin():
        row = await s.get(GoogleAuth, 1)
        assert row is not None
        row.access_expires_at = datetime.now(UTC) - timedelta(minutes=1)
    fake.refresh = "invalid_grant"

    state = (await auth_client.get("/api/calendar/calendars")).json()

    assert state["state"] == "needs_reconnect" and state["problem"] is None
    assert [c["name"] for c in state["calendars"]][-1] == "Spark"  # still listed as last seen
    fake.refresh = "ok"
    assert await connect(auth_client, client, fake) == f"{LAPTOP}?calendar=connected"
    assert (await auth_client.get("/api/calendar")).json()["state"] == "connected"


async def test_google_out_of_reach_is_a_problem_not_a_disconnect(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    await connect(auth_client, client, fake)
    fake.down = True

    state = (await auth_client.get("/api/calendar/calendars")).json()

    assert state["state"] == "connected" and state["problem"] == "Can’t reach Google"
    fake.down = False
    assert (await auth_client.get("/api/calendar/calendars")).json()["problem"] is None


async def test_disconnect_revokes_and_forgets(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    await connect(auth_client, client, fake)

    state = (await auth_client.post("/api/calendar/disconnect")).json()

    revoked = [r for r in fake.requests if str(r.url) == google.REVOKE_URL]
    assert [parse_qs(r.content.decode())["token"] for r in revoked] == [["refresh-1"]]
    assert state["state"] == "not_connected" and state["calendars"] == []
    async with get_sessionmaker()() as s:
        assert await s.get(GoogleAuth, 1) is None


async def test_disconnect_offline_still_forgets_here(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    await connect(auth_client, client, fake)
    fake.down = True

    state = (await auth_client.post("/api/calendar/disconnect")).json()

    assert state["state"] == "not_connected"


async def test_connect_from_the_phone_is_refused(
    auth_client: AsyncClient, fake: FakeGoogle
) -> None:
    response = await auth_client.get(
        "/api/calendar/connect", params={"return_to": "https://laptop.tail1234.ts.net/settings"}
    )
    assert response.status_code == 409
    assert "laptop's browser" in response.json()["detail"]


async def test_connect_without_a_client_explains_setup(
    auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "google_client_id", None)
    response = await auth_client.get("/api/calendar/connect", params={"return_to": LAPTOP})
    assert response.status_code == 409 and "SETUP_CALENDAR" in response.json()["detail"]
    assert (await auth_client.get("/api/calendar")).json()["configured"] is False


async def test_a_callback_spark_didnt_start_is_refused(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    response = await client.get("/api/calendar/callback", params={"state": "made-up", "code": "x"})
    assert response.status_code == 400 and "press Connect again" in response.text

    # and a real one works once only
    first = await auth_client.get("/api/calendar/connect", params={"return_to": LAPTOP})
    query = {k: v[0] for k, v in parse_qs(urlsplit(first.headers["location"]).query).items()}
    fake.challenge = query["code_challenge"]
    ok = await client.get(
        "/api/calendar/callback", params={"state": query["state"], "code": "the-code"}
    )
    again = await client.get(
        "/api/calendar/callback", params={"state": query["state"], "code": "the-code"}
    )
    assert ok.status_code == 302 and again.status_code == 400


async def test_declining_or_unticking_the_calendar_connects_nothing(
    auth_client: AsyncClient, client: AsyncClient, fake: FakeGoogle
) -> None:
    start = await auth_client.get("/api/calendar/connect", params={"return_to": LAPTOP})
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    denied = await client.get(
        "/api/calendar/callback", params={"state": state, "error": "access_denied"}
    )
    assert denied.headers["location"] == f"{LAPTOP}?calendar=denied"

    fake.scope = "openid"  # the calendar box left unticked on Google's page
    assert await connect(auth_client, client, fake) == f"{LAPTOP}?calendar=no_scope"
    assert (await auth_client.get("/api/calendar")).json()["state"] == "not_connected"


async def test_settings_need_sign_in(client: AsyncClient) -> None:
    assert (await client.get("/api/calendar")).status_code == 401
    assert (await client.post("/api/calendar/disconnect")).status_code == 401
