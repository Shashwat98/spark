"""`chat_notes`: answer a question from your notes, citing them (P2-10, D-076). Interactive.

1. **Retrieve:** the question is embedded and `hybrid` picks up to MAX_SOURCES chunks (at
   most two per note). Nothing found: a plain "not in your notes" answer, no model call.
2. **Answer:** the passages go to the model numbered [1]…[n]. A long chunk is cut to the
   PASSAGE_CHARS around the sentences that share the most words with the question, to keep
   the prompt short (prompt reading is the slow part on this laptop, D-067). The
   answer streams; the partial text is saved on the job about twice a second, so the app
   can show it growing (it polls).
3. **Validate:** the finished answer must cite passages that exist ([n]), or say the notes
   don't cover it. Then it's stored with its citations. An answer that doesn't validate is
   cleared from the job and retried once with the error (D-069), so only a validated
   answer is ever kept.

Private notes keep the whole request on the laptop (D-070).
"""

import re
import time
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError, model_validator

from app.db import get_sessionmaker
from app.llm import client, prompts
from app.llm.router import LlmNotConfigured, route
from app.services import jobs as queue
from app.services.search import Hit, hybrid
from app.worker.handlers import InvalidOutput, JobContext, Park, handler
from app.worker.tasks.search import embed_query

MAX_SOURCES = 5
PASSAGE_CHARS = 1400  # ~350 tokens each: five passages read in ~45 s here
SAVE_EVERY_SECONDS = 0.5
NOT_IN_NOTES = "Your notes don't say."
_CITATION = re.compile(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]")


def where(locator: dict[str, Any] | None) -> str:
    """'p. 4', 'pp. 4–5' or a heading path, for a citation."""
    locator = locator or {}
    if "page" in locator:
        return f"p. {locator['page']}"
    if "pages" in locator:
        first, last = locator["pages"]
        return f"pp. {first}–{last}"
    return " › ".join(locator.get("heading_path", []))


def cited_numbers(answer: str) -> list[int]:
    """The passage numbers an answer cites: [2], [1, 3], [2-4]."""
    numbers: set[int] = set()
    for group in _CITATION.findall(answer):
        for part in re.split(r"\s*,\s*", group):
            bounds = [int(n) for n in re.split(r"\s*[–-]\s*", part)]
            numbers.update(range(bounds[0], bounds[-1] + 1))
    return sorted(numbers)


class ChatAnswer(BaseModel):
    """A finished answer: it cites only passages it was given, or says the notes don't
    cover the question."""

    model_config = ConfigDict(extra="forbid")

    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    passages: int
    cited: list[int] = []
    not_in_notes: bool = False  # it says the notes don't cover the question

    @model_validator(mode="after")
    def _citations(self) -> "ChatAnswer":
        numbers = cited_numbers(self.answer)
        outside = [n for n in numbers if not 1 <= n <= self.passages]
        if outside:
            raise ValueError(
                f"cite only passages [1] to [{self.passages}]; [{outside[0]}] doesn't exist"
            )
        said = self.answer.replace("’", "'").lower()
        self.not_in_notes = said.startswith(NOT_IN_NOTES.lower().rstrip("."))
        if not numbers and not self.not_in_notes:
            raise ValueError(
                f"cite the passages you used, like [1], or answer exactly: {NOT_IN_NOTES}"
            )
        self.cited = numbers
        return self


_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
# Words too common to say which sentence a question is about.
_COMMON = frozenset(
    "a about an and are as at be by can did do does for from how i in is it its my of on or "
    "the their them they this to was were what when where which who why with".split()
)


def _words(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if w not in _COMMON and len(w) > 2}


def focus(text: str, question: str, limit: int = PASSAGE_CHARS) -> str:
    """The part of a long chunk the question is about: the sentence sharing the most words
    with it, widened sentence by sentence (after, then before) up to `limit` characters.
    A chunk that fits is returned whole."""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    sentences = _SENTENCE_END.split(flat)
    asked = _words(question)
    best = max(range(len(sentences)), key=lambda i: (len(asked & _words(sentences[i])), -i))
    first = last = best
    size = len(sentences[best])
    while True:
        grown = False
        for i in (last + 1, first - 1):
            if 0 <= i < len(sentences) and size + 1 + len(sentences[i]) <= limit:
                size += 1 + len(sentences[i])
                first, last = min(first, i), max(last, i)
                grown = True
        if not grown:
            break
    window = " ".join(sentences[first : last + 1])
    if len(window) > limit:  # one sentence longer than the limit
        window = window[: limit - 1]
    return ("… " if first > 0 else "") + window + (" …" if last < len(sentences) - 1 else "")


def passages_text(hits: list[Hit], question: str) -> str:
    blocks = []
    for n, hit in enumerate(hits, start=1):
        place = where(hit.locator)
        text = focus(hit.text, question)
        blocks.append(f"[{n}] {hit.title}{f' ({place})' if place else ''}\n{text}")
    return "\n\n".join(blocks)


def source_json(n: int, hit: Hit) -> dict[str, Any]:
    return hit.as_json() | {"n": n, "where": where(hit.locator) or None}


async def _report(ctx: JobContext, output: dict[str, Any]) -> None:
    async with get_sessionmaker()() as session, session.begin():
        await queue.report(session, ctx.job_id, ctx.attempt, output)


@handler("chat_notes", uses_llm=True)
async def chat_notes(ctx: JobContext) -> dict[str, Any]:
    question = str(ctx.input["question"]).strip()
    vector, model = await embed_query(question)
    async with get_sessionmaker()() as session:
        hits = await hybrid(session, question, vector, model, limit=MAX_SOURCES, per_node=2)
    sources = [source_json(n, hit) for n, hit in enumerate(hits, start=1)]
    base = {"question": question, "sources": sources}
    if not hits:
        return base | {"answer": NOT_IN_NOTES, "citations": [], "grounded": False, "partial": False}

    prompt = prompts.load("chat_notes")
    try:
        chosen = route(prompt.task, private=any(h.private for h in hits))
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc
    ctx.record_prompt(prompt.task, prompt.version_label, chosen.model)
    messages = prompt.messages(
        {"question": question, "passages": passages_text(hits, question)}, ctx.previous_error
    )

    answer = ""
    saved_at = time.monotonic()
    try:
        async for piece in client.chat_stream(
            chosen, messages, temperature=prompt.temperature, max_tokens=prompt.max_tokens
        ):
            answer += piece
            if time.monotonic() - saved_at >= SAVE_EVERY_SECONDS:
                await _report(ctx, base | {"answer": answer, "partial": True})
                saved_at = time.monotonic()
        try:
            checked = ChatAnswer(answer=answer, passages=len(hits))
        except ValidationError as exc:
            raise InvalidOutput(
                "; ".join(str(e["msg"]).removeprefix("Value error, ") for e in exc.errors())
                + f". The answer was: {answer[:300]}"
            ) from exc
    except Exception:
        # Only a validated answer is kept: clear the partial text before the retry.
        await _report(ctx, base | {"answer": "", "partial": True})
        raise

    citations = [sources[n - 1] for n in checked.cited]
    return base | {
        "answer": checked.answer,
        "citations": citations,
        # Citing what the notes do cover after "Your notes don't say." isn't an answer.
        "grounded": bool(citations) and not checked.not_in_notes,
        "partial": False,
    }
