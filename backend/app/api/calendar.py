"""Google Calendar's connection (P3-10, D-097, D-108). Connect runs in the laptop's browser
only: `GET /calendar/connect` sends the browser to Google's consent page, and Google sends
it back to `GET /calendar/callback` (public: the single-use `state` proves it), which goes
on to Settings. The rest is for Settings on any device: the state, the calendars to read,
Sync now, whether timed tasks are sent, and Disconnect. The worker also syncs every 10
minutes, both ways (P3-11, P3-12)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import PlainTextResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.calendar import CalendarPatch, CalendarReadPatch, CalendarStatusOut
from app.services import calendar_read
from app.services import google_calendar as google
from app.services import settings as preferences

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/calendar", tags=["calendar"])
public = APIRouter(prefix="/calendar", tags=["calendar"])


async def _status(session: Session) -> CalendarStatusOut:
    return CalendarStatusOut.model_validate(await google.status(session))


@router.get("")
async def calendar_status(session: Session) -> CalendarStatusOut:
    return await _status(session)


@router.patch("")
async def change_calendar(patch: CalendarPatch, session: Session) -> CalendarStatusOut:
    """Send timed tasks to Google or not (P3-12). The next sync acts on it: Settings asks for
    one straight after, and the worker keeps trying if Google can't be reached."""
    await preferences.set_calendar_send_tasks(session, patch.send_tasks)
    await session.commit()
    return await _status(session)


@router.get("/connect", response_class=RedirectResponse, status_code=status.HTTP_302_FOUND)
async def connect(return_to: str) -> str:
    """Opened as a page in the laptop's browser (its session cookie signs it in)."""
    try:
        return google.begin(return_to)
    except google.NotConfigured as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env (docs/SETUP_CALENDAR.md).",
        ) from exc
    except google.NotLaptop as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Connect from Spark in the laptop's browser."
        ) from exc


@public.get("/callback", response_model=None)
async def callback(
    session: Session,
    state: str | None = None,
    code: str | None = None,
    error: str | None = None,
) -> RedirectResponse | PlainTextResponse:
    back = await google.finish(session, state, code, error)
    await session.commit()
    if back is None:
        return PlainTextResponse(
            "This sign-in link has expired. Go back to Spark's Settings and press Connect again.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return RedirectResponse(back, status_code=status.HTTP_302_FOUND)


@router.get("/calendars")
async def calendars(session: Session) -> CalendarStatusOut:
    """The calendars, fresh from Google when it can be reached (else as last seen)."""
    try:
        async with google.client() as http:
            await google.refresh_calendars(session, http)
    except (google.NotConnected, google.NeedsReconnect, google.Unreachable):
        pass  # the state says which
    await session.commit()
    return await _status(session)


@router.patch("/calendars")
async def choose_calendars(patch: CalendarReadPatch, session: Session) -> CalendarStatusOut:
    await google.set_read(session, patch.read)
    await session.commit()
    return await _status(session)


@router.post("/sync")
async def sync_now(session: Session) -> CalendarStatusOut:
    """Sync now, both ways (Settings' Sync calendar now, and after a change there).
    If the worker is syncing at that moment, this one leaves it to the worker."""
    try:
        async with google.client() as http:
            await calendar_read.sync(session, http)
    except (google.NotConnected, google.NeedsReconnect, google.Unreachable):
        pass  # the state says which
    await session.commit()
    return await _status(session)


@router.post("/disconnect")
async def disconnect(session: Session) -> CalendarStatusOut:
    async with google.client() as http:
        await google.disconnect(session, http)
    await session.commit()
    return await _status(session)
