"""Google Calendar's connection (P3-10, D-097, D-108): connect, the access token, the
calendars, disconnect.

- **Connect** is Google's OAuth flow for installed apps, on the laptop only. `begin` gives
  the consent page's address (the `calendar` scope only, PKCE, a single-use `state`);
  Google sends the browser back to the API's own loopback callback, and `finish` trades the
  code for tokens. A connect started anywhere but the laptop's browser is refused: Google
  can only come back to 127.0.0.1.
- **The token** lives in `google_auth` (one server-only row), never in `settings`, so the
  nightly backup leaves it out. Never synced, never exported.
- **Testing mode** (the owner's choice): Google ends the sign-in after 7 days. A refresh
  that Google refuses parks the connection as `needs_reconnect`; Settings says so calmly and
  Connect works again in one click. Google out of reach is only remembered as a problem; the
  next try may work.
- **Calendars:** every calendar the account sees becomes a `calendar_sync` row; the owner
  picks which to read. Spark finds the calendar it owns named "Spark", or creates it: P3-12
  writes timed tasks there.

Only the laptop talks to Google (D-097). Nothing here sends anything but OAuth parameters
and the Spark calendar's name; events are built and sent in `calendar_write` alone.
"""

import base64
import hashlib
import logging
import secrets
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import CalendarEvent, CalendarSync, GoogleAuth
from app.services import settings as preferences

log = logging.getLogger(__name__)

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
API = "https://www.googleapis.com/calendar/v3"
SCOPE = "https://www.googleapis.com/auth/calendar"
SPARK_CALENDAR = "Spark"
CALLBACK_PATH = "/api/calendar/callback"
PENDING_SECONDS = 600  # a consent page left open longer than this needs Connect again
TIMEOUT_SECONDS = 20
LOOPBACK = {"127.0.0.1", "localhost", "::1"}

UNREACHABLE = "Can’t reach Google"

_transport: httpx.AsyncBaseTransport | None = None


def use_transport(transport: httpx.AsyncBaseTransport | None) -> None:
    """Tests: send every request to Google through this transport (None: the network)."""
    global _transport
    _transport = transport


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT_SECONDS, transport=_transport)


class NotConfigured(Exception):
    """GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET isn't in .env."""


class NotLaptop(Exception):
    """Connect was started from a browser that isn't on the laptop."""


class NotConnected(Exception):
    """There's no Google sign-in."""


class NeedsReconnect(Exception):
    """Google refused the sign-in (expired or revoked): Connect again."""


class Unreachable(Exception):
    """Google couldn't be reached, or didn't answer properly; the next try may work."""


class NotFound(Unreachable):
    """404: no such calendar or event (any more)."""


class Refused(Unreachable):
    """400: Google won't take this request as it is; trying again won't help."""


class Gone(Exception):
    """410: the sync token is no longer valid; a full read is needed (P3-11)."""


# ---------------------------------------------------------------- connect


@dataclass
class _Pending:
    verifier: str
    return_to: str
    at: float


_pending: dict[str, _Pending] = {}  # by state; the API process is the one that gets the callback


def configured() -> bool:
    s = get_settings()
    return bool(s.google_client_id and s.google_client_secret)


def _client_fields() -> dict[str, str]:
    s = get_settings()
    if not (s.google_client_id and s.google_client_secret):
        raise NotConfigured
    return {
        "client_id": s.google_client_id,
        "client_secret": s.google_client_secret.get_secret_value(),
    }


def redirect_uri() -> str:
    """The API's own loopback address: Google accepts any port on 127.0.0.1 for a Desktop
    app client, so nothing needs registering in the console."""
    return f"http://127.0.0.1:{get_settings().api_port}{CALLBACK_PATH}"


def on_laptop(url: str) -> bool:
    parts = urlsplit(url)
    return parts.scheme == "http" and (parts.hostname or "") in LOOPBACK


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def begin(return_to: str) -> str:
    """The address of Google's consent page. `return_to` is where the browser goes after:
    Spark's Settings in the laptop's browser."""
    fields = _client_fields()
    if not on_laptop(return_to):
        raise NotLaptop
    now = time.monotonic()
    for state in [k for k, p in _pending.items() if now - p.at > PENDING_SECONDS]:
        del _pending[state]
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    _pending[state] = _Pending(verifier, return_to, now)
    params = {
        "client_id": fields["client_id"],
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": SCOPE,
        "state": state,
        "code_challenge": _challenge(verifier),
        "code_challenge_method": "S256",
        "access_type": "offline",  # a refresh token, so the worker can sync on its own
        "prompt": "consent",  # a new refresh token on every Connect, reconnects included
    }
    return f"{AUTH_URL}?{urlencode(params)}"


def _back(return_to: str, outcome: str) -> str:
    joiner = "&" if "?" in return_to else "?"
    return f"{return_to}{joiner}calendar={outcome}"


async def finish(
    session: AsyncSession, state: str | None, code: str | None, error: str | None
) -> str | None:
    """Google came back: keep the tokens and read the calendars. Returns where to send the
    browser (Settings, with `calendar=connected`, `denied`, `no_scope`, `unreachable` or
    `failed`), or None when the state isn't one Spark gave out (or has expired)."""
    pending = _pending.pop(state or "", None)
    if pending is None or time.monotonic() - pending.at > PENDING_SECONDS:
        return None
    if error or not code:
        return _back(pending.return_to, "denied")
    try:
        async with client() as http:
            response = await http.post(
                TOKEN_URL,
                data=_client_fields()
                | {
                    "code": code,
                    "code_verifier": pending.verifier,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri(),
                },
            )
            if response.status_code != 200:
                return _back(pending.return_to, "failed")
            token = response.json()
            if SCOPE not in str(token.get("scope", "")).split() or not token.get("refresh_token"):
                return _back(pending.return_to, "no_scope")  # the box was left unticked
            now = datetime.now(UTC)
            row = await session.get(GoogleAuth, 1)
            if row is None:
                row = GoogleAuth(id=1, refresh_token="", scope="", connected_at=now)
                session.add(row)
            row.refresh_token = token["refresh_token"]
            row.access_token = token.get("access_token")
            row.access_expires_at = now + timedelta(seconds=int(token.get("expires_in", 0)))
            row.scope = token["scope"]
            row.state = "connected"
            row.last_error = None
            row.connected_at = now
            await session.flush()
            try:
                await refresh_calendars(session, http)
            except (Unreachable, NeedsReconnect):
                pass  # connected; the list comes with the next look
    except httpx.TransportError:
        return _back(pending.return_to, "unreachable")
    return _back(pending.return_to, "connected")


# ---------------------------------------------------------------- the access token


async def _auth(session: AsyncSession) -> GoogleAuth:
    row = await session.get(GoogleAuth, 1)
    if row is None:
        raise NotConnected
    if row.state == "needs_reconnect":
        raise NeedsReconnect
    return row


async def access_token(
    session: AsyncSession, http: httpx.AsyncClient, *, fresh: bool = False
) -> str:
    """A working access token, refreshed when it's (nearly) expired or `fresh` is asked.
    Changes to the row are flushed; the caller commits, also when this raises."""
    row = await _auth(session)
    now = datetime.now(UTC)
    expires = row.access_expires_at
    if not fresh and row.access_token and expires and expires > now + timedelta(seconds=60):
        return row.access_token
    try:
        response = await http.post(
            TOKEN_URL,
            data=_client_fields()
            | {"refresh_token": row.refresh_token, "grant_type": "refresh_token"},
        )
    except httpx.TransportError as exc:
        row.last_error = UNREACHABLE
        await session.flush()
        raise Unreachable from exc
    if response.status_code in (400, 401) and _oauth_error(response) in (
        "invalid_grant",
        "unauthorized_client",
    ):
        row.state = "needs_reconnect"  # expired (Testing: 7 days) or revoked in Google
        row.access_token = None
        row.access_expires_at = None
        row.last_error = None
        await session.flush()
        raise NeedsReconnect
    if response.status_code != 200:
        row.last_error = "Google didn’t answer properly"
        await session.flush()
        raise Unreachable
    token = response.json()
    row.access_token = token["access_token"]
    row.access_expires_at = now + timedelta(seconds=int(token.get("expires_in", 0)))
    row.last_error = None
    await session.flush()
    return row.access_token


def _oauth_error(response: httpx.Response) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    return body.get("error") if isinstance(body, dict) else None


async def call(
    session: AsyncSession,
    http: httpx.AsyncClient,
    method: str,
    path: str,
    *,
    missing_ok: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    """One Calendar API request with a working token; a 401 refreshes the token once.
    With `missing_ok`, something no longer there (404 or 410) is {}, not a problem."""
    for attempt in (0, 1):
        token = await access_token(session, http, fresh=attempt == 1)
        try:
            response = await http.request(
                method, f"{API}{path}", headers={"Authorization": f"Bearer {token}"}, **kwargs
            )
        except httpx.TransportError as exc:
            await _remember(session, UNREACHABLE)
            raise Unreachable from exc
        if response.status_code == 401 and attempt == 0:
            continue
        if missing_ok and response.status_code in (404, 410):
            await _remember(session, None)
            return {}
        if response.status_code == 410:
            raise Gone  # an incremental sync's token is too old: read it all again
        if response.status_code >= 400:
            await _remember(session, "Google didn’t answer properly")
            if response.status_code == 404:
                raise NotFound
            if response.status_code == 400:
                log.warning("Google refused a %s: %s", method, _reason(response))
                raise Refused
            raise Unreachable
        await _remember(session, None)
        return response.json() if response.content else {}
    raise Unreachable  # pragma: no cover (the loop always returns or raises)


def _reason(response: httpx.Response) -> str:
    """Google's own short reason for a 400 (never the request, which holds a task's title)."""
    try:
        error = response.json()["error"]
        return str(error["errors"][0]["reason"])
    except (ValueError, KeyError, IndexError, TypeError):
        return "no reason given"


async def _remember(session: AsyncSession, problem: str | None) -> None:
    row = await session.get(GoogleAuth, 1)
    if row is not None and row.last_error != problem:
        row.last_error = problem
        await session.flush()


# ---------------------------------------------------------------- calendars


async def refresh_calendars(session: AsyncSession, http: httpx.AsyncClient) -> None:
    """Every calendar the account sees, as `calendar_sync` rows (the read choices kept);
    the account's address; and Spark's own calendar, found or made."""
    items: list[dict[str, Any]] = []
    page: str | None = None
    while True:
        params = {"pageToken": page} if page else {}
        data = await call(session, http, "GET", "/users/me/calendarList", params=params)
        items += data.get("items", [])
        page = data.get("nextPageToken")
        if not page:
            break
    known = {row.calendar_id: row for row in await session.scalars(select(CalendarSync))}
    seen: set[str] = set()
    for item in items:
        calendar_id = item["id"]
        seen.add(calendar_id)
        name = item.get("summaryOverride") or item.get("summary") or calendar_id
        row = known.get(calendar_id)
        if row is None:
            row = known[calendar_id] = CalendarSync(calendar_id=calendar_id, name=name)
            session.add(row)
        row.name = name
    for calendar_id in set(known) - seen:  # gone from the account
        await session.delete(known.pop(calendar_id))
    auth = await _auth(session)
    primary = next((i for i in items if i.get("primary")), None)
    auth.account = primary["id"] if primary else auth.account
    spark = next((r for r in known.values() if r.is_spark), None)
    if spark is None:
        owned = next(
            (
                i
                for i in items
                if i.get("summary") == SPARK_CALENDAR and i.get("accessRole") == "owner"
            ),
            None,
        )
        if owned is None:
            made = await call(session, http, "POST", "/calendars", json={"summary": SPARK_CALENDAR})
            owned = {"id": made["id"]}
            known[made["id"]] = CalendarSync(calendar_id=made["id"], name=SPARK_CALENDAR)
            session.add(known[made["id"]])
        known[owned["id"]].is_spark = True
        known[owned["id"]].read = False  # Spark's own events come back through P3-12
    await session.flush()


async def set_read(session: AsyncSession, read: dict[str, bool]) -> None:
    """Choose the calendars to read. Spark's own calendar isn't one of the choices."""
    for calendar_id, value in read.items():
        row = await session.get(CalendarSync, calendar_id)
        if row is not None and not row.is_spark:
            row.read = value
    await session.flush()


# ---------------------------------------------------------------- disconnect


async def disconnect(session: AsyncSession, http: httpx.AsyncClient) -> bool:
    """Revoke the sign-in at Google and forget it here, with the calendars. Returns whether
    Google confirmed; offline, it's forgotten here anyway (Google's own page can revoke it)."""
    row = await session.get(GoogleAuth, 1)
    if row is None:
        return True
    try:
        response = await http.post(REVOKE_URL, data={"token": row.refresh_token})
        revoked = response.status_code == 200 or _oauth_error(response) == "invalid_token"
    except httpx.TransportError:
        revoked = False
    await session.delete(row)
    await session.execute(delete(CalendarSync))
    await session.execute(
        update(CalendarEvent)
        .where(CalendarEvent.deleted_at.is_(None))
        .values(deleted_at=func.now(), updated_at=func.now())
    )  # tombstones, so the devices let them go too
    await session.flush()
    return revoked


# ---------------------------------------------------------------- the state, for Settings


async def status(session: AsyncSession) -> dict[str, Any]:
    row = await session.get(GoogleAuth, 1)
    calendars = (
        await session.scalars(
            select(CalendarSync).order_by(CalendarSync.is_spark, func.lower(CalendarSync.name))
        )
    ).all()
    last_synced = max(
        (c.last_synced_at for c in calendars if (c.read or c.is_spark) and c.last_synced_at),
        default=None,
    )
    return {
        "configured": configured(),
        "state": "not_connected" if row is None else row.state,
        "account": row.account if row else None,
        "problem": row.last_error if row else None,
        "last_synced_at": last_synced,
        "send_tasks": await preferences.calendar_send_tasks(session),
        "calendars": [
            {"id": c.calendar_id, "name": c.name, "read": c.read, "is_spark": c.is_spark}
            for c in calendars
        ]
        if row
        else [],
    }
