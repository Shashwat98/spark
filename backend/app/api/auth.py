from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.auth import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_SECONDS,
    make_session,
    token_matches,
)
from app.config import Settings, get_settings
from app.schemas.auth import LoginRequest, SessionStatus

# Public: the only API route that works without credentials.
public_router = APIRouter(prefix="/auth", tags=["auth"])

# Protected: mounted under the authenticated /api router.
router = APIRouter(prefix="/auth", tags=["auth"])


@public_router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
async def login(
    body: LoginRequest,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Exchange the API token for a session cookie (HTTP-only, Secure, SameSite=Strict)."""
    if not token_matches(body.token, settings):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="That token doesn't match")
    response.set_cookie(
        SESSION_COOKIE,
        make_session(settings),
        max_age=SESSION_MAX_AGE_SECONDS,
        path="/",
        httponly=True,
        secure=True,
        samesite="strict",
    )


@router.get("/session")
async def session_status() -> SessionStatus:
    """200 when the request is authenticated; 401 otherwise (via the /api router)."""
    return SessionStatus(authenticated=True)
