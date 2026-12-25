"""The worker loop (ARCHITECTURE §5, D-063, D-064).

One job at a time per worker. LLM jobs also hold a Postgres advisory lock, so even two
worker processes never run two LLM jobs at once on this laptop. Before claiming LLM work
the worker checks that Ollama answers; while it doesn't, LLM jobs stay queued (checked
again with backoff) and other jobs carry on.

Each claim has a lease, extended while the handler runs. If the worker dies, the lease
runs out and `recover_expired` (run every half minute) puts the job back in the queue.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

import httpx
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, async_sessionmaker

from app.export.schedule import is_due
from app.models import Job
from app.models.jobs import PRIORITY_BACKGROUND
from app.services import ai_status, calendar_read, radar, research_forms
from app.services import google_calendar as google
from app.services import jobs as queue
from app.services.suggestions import SUGGESTABLE_TYPES
from app.worker.handlers import (
    HANDLERS,
    HandlerSpec,
    InvalidOutput,
    JobContext,
    Park,
    Transient,
    Yield,
)

log = logging.getLogger(__name__)

LEASE = timedelta(minutes=2)
POLL_SECONDS = 2.0
RECOVER_EVERY_SECONDS = 30.0
# Captures that never had ingestion (Phase 1's backlog) are queued at start, then hourly.
SWEEP_EVERY_SECONDS = 3600.0
# The radar runs nightly, at the first chance after 03:00 (like the export, D-056).
RADAR_CHECK_EVERY_SECONDS = 300.0
# Transient errors: retried after these delays, then parked (1 try + 3 retries).
TRANSIENT_DELAYS = (timedelta(seconds=30), timedelta(minutes=2), timedelta(minutes=10))
# Validation errors: one retry with the error, then parked.
MAX_INVALID_ATTEMPTS = 2
# Waits between Ollama checks while it doesn't answer.
OLLAMA_BACKOFF_SECONDS = (5.0, 15.0, 30.0, 60.0, 120.0, 300.0)
LLM_LOCK_SQL = "hashtext('spark.llm')"

OllamaCheck = Callable[[], Awaitable[bool]]


class Worker:
    def __init__(
        self,
        sessionmaker: async_sessionmaker[AsyncSession],
        ollama_check: OllamaCheck,
        handlers: Mapping[str, HandlerSpec] = HANDLERS,
        *,
        lease: timedelta = LEASE,
        poll_seconds: float = POLL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        calendar: bool = True,
    ) -> None:
        self.sessionmaker = sessionmaker
        self.ollama_check = ollama_check
        self.handlers = handlers
        self.lease = lease
        self.poll_seconds = poll_seconds
        self.clock = clock
        self.calendar = calendar  # sync Google Calendar every 10 minutes (P3-11)
        self._ollama_ok = False
        self._ollama_failures = 0
        self._next_ollama_check = 0.0
        self._lock_conn: AsyncConnection | None = None

    # ------------------------------------------------------------ Ollama

    async def llm_available(self) -> bool:
        """Ollama's state, re-checked before each LLM claim, with backoff while it's down."""
        now = self.clock()
        if not self._ollama_ok and now < self._next_ollama_check:
            return False
        self._ollama_ok = await self.ollama_check()
        if self._ollama_ok:
            if self._ollama_failures:
                log.info("Ollama is answering again.")
            self._ollama_failures = 0
        else:
            delay = OLLAMA_BACKOFF_SECONDS[
                min(self._ollama_failures, len(OLLAMA_BACKOFF_SECONDS) - 1)
            ]
            self._ollama_failures += 1
            self._next_ollama_check = now + delay
            log.info("Ollama isn't answering; LLM jobs wait. Next check in %.0f s.", delay)
        return self._ollama_ok

    # ------------------------------------------------------------ the LLM lock

    async def _lock_connection(self) -> AsyncConnection:
        if self._lock_conn is None:
            bind: Any = self.sessionmaker.kw["bind"]
            self._lock_conn = await bind.connect()
            await self._lock_conn.execution_options(isolation_level="AUTOCOMMIT")
        return self._lock_conn

    async def _try_llm_lock(self) -> bool:
        conn = await self._lock_connection()
        return bool(await conn.scalar(text(f"SELECT pg_try_advisory_lock({LLM_LOCK_SQL})")))

    async def _release_llm_lock(self) -> None:
        conn = await self._lock_connection()
        await conn.scalar(text(f"SELECT pg_advisory_unlock({LLM_LOCK_SQL})"))

    async def close(self) -> None:
        if self._lock_conn is not None:
            await self._lock_conn.close()  # also releases the lock if it's held
            self._lock_conn = None

    # ------------------------------------------------------------ one job

    async def run_once(self) -> bool:
        """Claim and run the most urgent job this worker can take. True if one ran."""
        plain = [k for k, spec in self.handlers.items() if not spec.uses_llm]
        llm = [k for k, spec in self.handlers.items() if spec.uses_llm]
        holds_lock = False
        if llm and await self._queued(llm) and await self.llm_available():
            holds_lock = await self._try_llm_lock()
        try:
            kinds = plain + llm if holds_lock else plain
            async with self.sessionmaker() as session, session.begin():
                job = await queue.claim(session, kinds, self.lease)
            if job is None:
                return False
            if holds_lock and not self.handlers[job.kind].uses_llm:
                await self._release_llm_lock()
                holds_lock = False
            await self._run(job)
            return True
        finally:
            if holds_lock:
                await self._release_llm_lock()

    async def _queued(self, kinds: list[str]) -> bool:
        """Is any job of these kinds ready? (Avoids checking Ollama when there's no LLM work.)"""
        async with self.sessionmaker() as session:
            found = await session.scalar(
                text(
                    "SELECT 1 FROM jobs WHERE status = 'queued' AND kind = ANY(:kinds) "
                    "AND run_after <= now() LIMIT 1"
                ),
                {"kinds": kinds},
            )
            return found is not None

    async def _run(self, job: Job) -> None:
        spec = self.handlers[job.kind]
        ctx = JobContext(
            job_id=job.id,
            kind=job.kind,
            input=job.input,
            attempt=job.attempts,
            previous_error=job.error,
        )
        heartbeat = asyncio.create_task(self._heartbeat(job))
        try:
            output = await spec.run(ctx)
        except asyncio.CancelledError:
            # The worker is stopping: hand the job back; this attempt doesn't count.
            await self._settle(job, queue.release)
            raise
        except (InvalidOutput, ValidationError) as exc:
            await self._invalid(job, exc)
        except (Transient, httpx.TransportError, TimeoutError) as exc:
            await self._transient(job, exc)
        except Park as exc:
            log.info("Parked %s %s: %s", job.kind, job.id, exc)
            await self._settle(job, queue.stop, "parked", str(exc))
        except Yield as exc:
            log.info("Paused %s %s to let other work run: %s", job.kind, job.id, exc)
            await self._settle(job, queue.release)
        except Exception as exc:
            log.exception("Job %s %s failed", job.kind, job.id)
            await self._settle(job, queue.stop, "failed", f"{type(exc).__name__}: {exc}")
        else:
            await self._settle(job, queue.complete, output, ctx.prompt)
        finally:
            heartbeat.cancel()

    async def _invalid(self, job: Job, exc: Exception) -> None:
        error = f"The output didn't validate: {exc}"
        if job.attempts < MAX_INVALID_ATTEMPTS:
            await self._settle(job, queue.retry, error, timedelta(0))
        else:
            await self._settle(job, queue.stop, "parked", error)

    async def _transient(self, job: Job, exc: Exception) -> None:
        if isinstance(exc, Transient) and str(exc):
            error = str(exc)  # already says what happened
        else:
            error = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
        if job.attempts <= len(TRANSIENT_DELAYS):
            delay = TRANSIENT_DELAYS[job.attempts - 1]
            log.info("Retrying %s %s in %s: %s", job.kind, job.id, delay, error)
            await self._settle(job, queue.retry, error, delay)
        else:
            await self._settle(job, queue.stop, "parked", error)

    async def _settle(self, job: Job, action: Callable[..., Awaitable[bool]], *args: Any) -> None:
        async with self.sessionmaker() as session, session.begin():
            current = await action(session, job.id, job.attempts, *args)
        if not current:
            # The lease ran out and another claim took over; this result is dropped.
            log.warning("Dropped the result of %s %s: its claim had expired", job.kind, job.id)

    async def _heartbeat(self, job: Job) -> None:
        while True:
            await asyncio.sleep(self.lease.total_seconds() / 3)
            async with self.sessionmaker() as session, session.begin():
                if not await queue.extend_lease(session, job.id, job.attempts, self.lease):
                    return

    # ------------------------------------------------------------ the heartbeat

    async def announce(self, *, running: bool = True) -> None:
        """Tell the API this worker is alive and which kinds it runs (D-071)."""
        kinds = list(self.handlers)
        llm_kinds = [k for k, spec in self.handlers.items() if spec.uses_llm]
        async with self.sessionmaker() as session, session.begin():
            await ai_status.announce(session, kinds, llm_kinds, running=running)

    async def _announce_forever(self) -> None:
        while True:
            try:
                await self.announce()
            except Exception:  # a missed heartbeat only makes the status stale
                log.warning("Couldn't announce the worker", exc_info=True)
            await asyncio.sleep(ai_status.ANNOUNCE_EVERY.total_seconds())

    # ------------------------------------------------------------ the loop

    async def recover(self) -> int:
        async with self.sessionmaker() as session, session.begin():
            count = await queue.recover_expired(session)
        if count:
            log.info("Put %d job(s) from a stopped worker back in the queue", count)
        return count

    async def sweep(self) -> int:
        """Queue work nothing else will: unread captures, chunks with no embedding,
        embedded nodes that never had link suggestions, and ideas with no research form."""
        async with self.sessionmaker() as session, session.begin():
            unread = await queue.sweep_unprocessed(session) if "ingest_node" in self.handlers else 0
            unembedded = (
                await queue.sweep_unembedded(session) if "embed_node" in self.handlers else 0
            )
            unlinked = (
                await queue.sweep_unlinked(session, SUGGESTABLE_TYPES)
                if "link_suggest" in self.handlers
                else 0
            )
            formless = (
                await research_forms.sweep(session) if "research_form" in self.handlers else 0
            )
        if unread:
            log.info("Queued %d capture(s) that hadn't been read yet", unread)
        if unembedded:
            log.info("Queued embedding for %d node(s) with chunks left unembedded", unembedded)
        if unlinked:
            log.info("Queued link suggestions for %d node(s)", unlinked)
        if formless:
            log.info("Queued research forms for %d idea(s)", formless)
        return unread + unembedded + unlinked + formless

    async def radar_if_due(self) -> bool:
        """Queue the nightly radar run (P2-13) if none was asked for since the last 03:00
        and some idea has queries. Returns whether it queued one."""
        if "radar_fetch" not in self.handlers:
            return False
        async with self.sessionmaker() as session, session.begin():
            asked = radar.parse_time((await radar.read_state(session)).get("queued_at"))
            if not is_due(asked, datetime.now().astimezone()):
                return False
            if not await radar.active_queries(session):
                return False
            await radar.start_run(session, "nightly", PRIORITY_BACKGROUND)
        log.info("Queued the nightly research radar")
        return True

    async def calendar_if_due(self) -> bool:
        """Sync Google Calendar both ways (P3-11, P3-12) while it's connected. Returns whether
        it did.
        A sync that can't reach Google, or waits for Reconnect, is only remembered for
        Settings; it never stops the worker."""
        try:
            async with self.sessionmaker() as session:
                if not await calendar_read.connected(session):
                    return False
            async with google.client() as http, self.sessionmaker() as session:
                try:
                    counts = await calendar_read.sync(session, http)
                except (google.NotConnected, google.NeedsReconnect, google.Unreachable) as exc:
                    log.info("Calendar sync waits: %s", type(exc).__name__)
                    counts = None
                await session.commit()  # the counts, or the problem for Settings
            if counts and any(counts[k] for k in ("changed", "removed", "tasks", "sent")):
                log.info(
                    "Calendar: %d changed, %d removed, %d task(s) changed, %d sent",
                    *(counts[k] for k in ("changed", "removed", "tasks", "sent")),
                )
            return counts is not None
        except Exception:
            log.exception("Calendar sync failed")
            return False

    async def run_forever(self, stop: asyncio.Event) -> None:
        """Run jobs until `stop` is set; idle, poll every few seconds."""
        next_recover = next_sweep = next_radar = next_calendar = 0.0
        heartbeat = asyncio.create_task(self._announce_forever())
        try:
            while not stop.is_set():
                if self.clock() >= next_recover:
                    await self.recover()
                    next_recover = self.clock() + RECOVER_EVERY_SECONDS
                if self.clock() >= next_sweep:
                    await self.sweep()
                    next_sweep = self.clock() + SWEEP_EVERY_SECONDS
                if self.clock() >= next_radar:
                    await self.radar_if_due()
                    next_radar = self.clock() + RADAR_CHECK_EVERY_SECONDS
                if self.calendar and self.clock() >= next_calendar:
                    await self.calendar_if_due()
                    next_calendar = self.clock() + calendar_read.EVERY.total_seconds()
                # Fading suggestions needs no schedule: they're hidden past expires_at (D-077).
                if not await self.run_once():
                    try:
                        await asyncio.wait_for(stop.wait(), self.poll_seconds)
                    except TimeoutError:
                        pass
        finally:
            heartbeat.cancel()
            try:
                await self.announce(running=False)
            except Exception:
                log.warning("Couldn't announce that the worker stopped", exc_info=True)
            await self.close()
