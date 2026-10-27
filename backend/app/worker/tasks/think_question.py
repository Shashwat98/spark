"""`think_question`: the next question in Think with me (P2-19, SCREENS §9.3, D-085). Interactive.

One job a question. The device sends what the entry said when the session began and this
session's questions with their answers (an empty answer is a skip); the model asks one
short, open question. It streams: the partial text is saved on the job about twice a
second, so the app can show it growing. The finished question must be one sentence ending
in "?", or it's retried once with the error (D-069).

An entry with nothing written yet, and no questions, gets the opening question without
the model. Journal entries are private: the request always stays on the laptop (D-070).
"""

import re
import time
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError, field_validator

from app.db import get_sessionmaker
from app.llm import client, prompts
from app.llm.router import LlmNotConfigured, route
from app.services import jobs as queue
from app.worker.handlers import InvalidOutput, JobContext, Park, handler

OPENER = "What’s on your mind?"
ENTRY_CHARS = 2400  # the latest part of the entry: prompt reading is the slow part (D-067)
ANSWER_CHARS = 600
SAVE_EVERY_SECONDS = 0.5
_LABEL = re.compile(r"^(?:question|q)\s*[:.\-–]\s*", re.IGNORECASE)


class ThinkQuestion(BaseModel):
    """One short, open question."""

    model_config = ConfigDict(extra="forbid")

    question: Annotated[str, StringConstraints(min_length=5, max_length=220)]

    @field_validator("question", mode="before")
    @classmethod
    def _tidy(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        text = " ".join(value.split())
        text = _LABEL.sub("", text).strip().strip("\"“”'*_").strip()
        return text

    @field_validator("question")
    @classmethod
    def _one_question(cls, value: str) -> str:
        if not value.endswith("?"):
            raise ValueError("reply with one question ending in a question mark")
        if value.count("?") > 1:
            raise ValueError("ask exactly one question, not several")
        return value


def latest(entry: str, limit: int = ENTRY_CHARS) -> str:
    """The end of a long entry, from a paragraph or sentence start where there is one."""
    text = entry.strip()
    if len(text) <= limit:
        return text
    tail = text[-limit:]
    cut = max(tail.find("\n"), tail.find(". ") + 1)
    return "…" + (tail[cut:] if 0 < cut < limit // 3 else tail).lstrip()


def turns_text(turns: list[dict[str, Any]]) -> str:
    if not turns:
        return "None yet: this is the first question."
    lines = []
    for turn in turns:
        answer = " ".join(str(turn.get("answer") or "").split())[:ANSWER_CHARS]
        lines.append(f"Q: {turn.get('question', '')}\nA: {answer or '(skipped)'}")
    return "\n".join(lines)


async def _report(ctx: JobContext, output: dict[str, Any]) -> None:
    async with get_sessionmaker()() as session, session.begin():
        await queue.report(session, ctx.job_id, ctx.attempt, output)


@handler("think_question", uses_llm=True)
async def think_question(ctx: JobContext) -> dict[str, Any]:
    entry = str(ctx.input.get("entry") or "")
    turns = list(ctx.input.get("turns") or [])
    if not entry.strip() and not turns:
        return {"question": OPENER, "partial": False}

    prompt = prompts.load("think_question")
    try:
        chosen = route(prompt.task, private=True)  # a journal entry is always private
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc
    ctx.record_prompt(prompt.task, prompt.version_label, chosen.model)
    messages = prompt.messages(
        {"entry": latest(entry) or "(nothing yet)", "turns": turns_text(turns)}, ctx.previous_error
    )

    text = ""
    saved_at = time.monotonic()
    try:
        async for piece in client.chat_stream(
            chosen, messages, temperature=prompt.temperature, max_tokens=prompt.max_tokens
        ):
            text += piece
            if time.monotonic() - saved_at >= SAVE_EVERY_SECONDS:
                await _report(ctx, {"question": text, "partial": True})
                saved_at = time.monotonic()
        try:
            checked = ThinkQuestion(question=text)
        except ValidationError as exc:
            raise InvalidOutput(
                "; ".join(str(e["msg"]).removeprefix("Value error, ") for e in exc.errors())
                + f". You wrote: {text[:200]}"
            ) from exc
    except Exception:
        # Only a validated question is kept: clear the partial text before the retry.
        await _report(ctx, {"question": "", "partial": True})
        raise
    return {"question": checked.question, "partial": False}
