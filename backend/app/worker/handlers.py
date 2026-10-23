"""Job handlers: one async function per job kind, and how they report trouble.

A handler gets a JobContext and returns the job's output (a JSON object) or None. It
says what went wrong by raising:

- InvalidOutput: the model's answer didn't validate. The job is retried once, with the
  error in `ctx.previous_error` so the prompt can say what to fix; then it's parked.
- Transient: the network or a timeout. Up to 3 retries with backoff, then parked.
  httpx transport errors and timeouts count as Transient without wrapping.
- Park: the job can't be done as it stands (e.g. a scanned PDF needs OCR). Parked now.
- Yield: more to do, but let more urgent work go first. The job goes back to the queue
  at once (same row, same priority; the attempt doesn't count) and resumes when it's
  claimed again. A long summary works in slices this way (P2-09, D-075).

Anything else is a bug: the job fails at once with the error, for a person to look at.
Handlers for each kind arrive with their tickets (P2-04 onwards); until a kind has one,
its jobs stay queued.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any


class JobError(Exception):
    """Base for the outcomes a handler can choose."""


class InvalidOutput(JobError):
    """The model's output failed schema validation."""


class Transient(JobError):
    """A network problem or timeout; worth trying again later."""


class Park(JobError):
    """Can't be done as it stands; needs a person (the message says why)."""


class Yield(JobError):
    """Not finished: back to the queue now, so a more urgent job can be claimed first."""


@dataclass
class JobContext:
    job_id: uuid.UUID
    kind: str
    input: dict[str, Any]
    attempt: int  # 1 on the first try
    previous_error: str | None  # the validation error from the last try, if any
    prompt: dict[str, str | None] = field(
        default_factory=lambda: {"prompt_name": None, "prompt_version": None, "model": None}
    )

    def record_prompt(self, name: str, version: str, model: str) -> None:
        """Every LLM job records its prompt and model (CLAUDE.md, ARCHITECTURE §7)."""
        self.prompt = {"prompt_name": name, "prompt_version": version, "model": model}


Handler = Callable[[JobContext], Awaitable[dict[str, Any] | None]]


@dataclass(frozen=True)
class HandlerSpec:
    run: Handler
    uses_llm: bool  # LLM jobs run one at a time and only while Ollama answers


HANDLERS: dict[str, HandlerSpec] = {}


def handler(kind: str, *, uses_llm: bool) -> Callable[[Handler], Handler]:
    """Register a handler for a job kind."""

    def register(run: Handler) -> Handler:
        if kind in HANDLERS:
            raise ValueError(f"A handler for {kind} is already registered.")
        HANDLERS[kind] = HandlerSpec(run, uses_llm)
        return run

    return register
