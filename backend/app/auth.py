"""Single-user auth (ARCHITECTURE.md §3, D-039).

The one secret is SPARK_API_TOKEN. A client either sends it as `Authorization: Bearer`
or exchanges it once at POST /api/auth/login for a session cookie. The cookie is
stateless: it holds the time it was issued plus an HMAC keyed from the token, so it
survives API restarts and rotating the token signs every device out.
"""

import hashlib
import hmac
import logging
import time
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings

log = logging.getLogger(__name__)

SESSION_COOKIE = "spark_session"
SESSION_MAX_AGE_SECONDS = 400 * 24 * 3600  # Chrome's cap for cookie lifetime (D-039)
_SESSION_VERSION = "v1"

_bearer = HTTPBearer(auto_error=False)


def _configured_token(settings: Settings) -> str:
    if settings.spark_api_token is None:
        # The API refuses to start without a token, so this is a misconfiguration: fail closed.
        log.error("SPARK_API_TOKEN is not set; rejecting all authenticated requests")
        raise _unauthorized()
    return settings.spark_api_token.get_secret_value()


def _unauthorized(detail: str = "Not signed in") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def token_matches(candidate: str, settings: Settings) -> bool:
    return hmac.compare_digest(candidate.encode(), _configured_token(settings).encode())


def _signature(issued_at: int, token: str) -> str:
    key = hashlib.sha256(f"spark-session-{_SESSION_VERSION}:{token}".encode()).digest()
    message = f"{_SESSION_VERSION}.{issued_at}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def make_session(settings: Settings, now: float | None = None) -> str:
    issued_at = int(time.time() if now is None else now)
    return f"{_SESSION_VERSION}.{issued_at}.{_signature(issued_at, _configured_token(settings))}"


def session_is_valid(value: str, settings: Settings, now: float | None = None) -> bool:
    try:
        version, issued_raw, signature = value.split(".")
        issued_at = int(issued_raw)
    except ValueError:
        return False
    if version != _SESSION_VERSION:
        return False
    expected = _signature(issued_at, _configured_token(settings))
    if not hmac.compare_digest(signature, expected):
        return False
    age = (time.time() if now is None else now) - issued_at
    return 0 <= age <= SESSION_MAX_AGE_SECONDS


async def require_auth(
    settings: Annotated[Settings, Depends(get_settings)],
    bearer: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> None:
    """Dependency for every route except /health and /api/auth/login."""
    if bearer is not None and token_matches(bearer.credentials, settings):
        return
    if session is not None and session_is_valid(session, settings):
        return
    raise _unauthorized()
