"""`companion_note`: Today's note from computed facts (P2-23, SCREENS §2.2, D-089).

Queued by `POST /companion/note` when today's note is missing or stale. The facts are
computed again here (SQL, `services/companion.facts`), so the note always matches what's
stored; the model only words them (prompt `companion_note`). The line is checked
(`companion.check_note`: one or two short sentences, no guilt words, only the facts'
numbers) and retried once with the reason (D-069); if it fails again the job fails and the
device keeps its canned line.

The facts carry no private text, but they're personal: always the local model.
"""

from datetime import UTC, date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from app.db import get_sessionmaker
from app.llm import client, prompts
from app.llm.router import LlmNotConfigured, route
from app.services import companion
from app.worker.handlers import InvalidOutput, JobContext, Park, handler


class CompanionNote(BaseModel):
    """One kind line; `allowed` (from the facts) is checked in `checked`."""

    model_config = ConfigDict(extra="forbid")

    text: str

    @field_validator("text")
    @classmethod
    def _shape(cls, value: str) -> str:
        return " ".join(value.split())


def checked(text: str, allowed: set[float]) -> str:
    try:
        note = CompanionNote(text=text).text
        return companion.check_note(note, allowed)
    except (ValueError, ValidationError) as exc:
        raise InvalidOutput(f"{exc}. You wrote: {text[:200]}") from exc


@handler("companion_note", uses_llm=True)
async def companion_note(ctx: JobContext) -> dict[str, Any]:
    day = date.fromisoformat(str(ctx.input["day"]))
    async with get_sessionmaker()() as session:
        found = await companion.facts(session, day)
        sha = companion.fingerprint(found)
        if companion.fresh(await companion.stored(session), day, sha, datetime.now(UTC)):
            note = await companion.stored(session)
            return {"skipped": "fresh", "text": (note or {}).get("text")}
    if not companion.has_news(found):
        return {"skipped": "nothing yet", "text": None}

    prompt = prompts.load("companion_note")
    try:
        chosen = route(prompt.task, private=True)
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc
    ctx.record_prompt(prompt.task, prompt.version_label, chosen.model)
    messages = prompt.messages({"facts": companion.facts_text(found)}, ctx.previous_error)
    reply = ""
    async for piece in client.chat_stream(
        chosen, messages, temperature=prompt.temperature, max_tokens=prompt.max_tokens
    ):
        reply += piece
    text = checked(reply, companion.allowed_numbers(found))

    async with get_sessionmaker()() as session, session.begin():
        await companion.save(
            session,
            day,
            text,
            sha,
            {"prompt": f"{prompt.task} {prompt.version_label}", "model": chosen.model},
        )
    return {"text": text, "facts": found}
