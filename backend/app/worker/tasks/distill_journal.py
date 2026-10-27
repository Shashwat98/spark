"""`distill_journal`: propose what a journal entry leaves in the brain (P2-20, D-086).

Queued when a `distill_requested` event syncs (D-023), online or offline alike.

1. **Neighbours:** the latest part of the entry is embedded, and up to 8 live notes,
   ideas, papers and topics closest to it are offered as things to link to.
2. **Proposals:** the model returns 0–5 items (prompt `distill_journal`), each a note or
   an idea with a short title, one sentence, and at most two neighbours by number. The
   answer is validated (`Distillation`) and retried once with the error (D-069).
3. **Saved** as suggested nodes and edges (`services/distill.py`), and the entry is
   marked answered. A request already answered, or for an entry deleted since, is skipped.

The entry is private: the whole request stays on the laptop (D-070).
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.structured import generate
from app.models import Event, Node
from app.services import distill
from app.worker.handlers import JobContext, handler
from app.worker.tasks.search import embed_query
from app.worker.tasks.think_question import latest

ENTRY_CHARS = 4000  # the latest part of a long entry (prompt reading is the slow part, D-067)
EMBED_CHARS = 2000


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["note", "idea"]
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    # One sentence: proposals are short, so a transcript never enters the graph.
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=240)]
    links: Annotated[list[int], Field(max_length=2)] = []

    @field_validator("body")
    @classmethod
    def _one_line(cls, value: str) -> str:
        if "\n" in value:
            raise ValueError("the body is one sentence on one line")
        return value


class Distillation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proposals: Annotated[list[Proposal], Field(max_length=5)]

    @model_validator(mode="after")
    def _distinct(self) -> "Distillation":
        titles = [p.title.casefold() for p in self.proposals]
        if len(set(titles)) != len(titles):
            raise ValueError("each proposal needs its own title")
        return self


def checked_against(count: int) -> type[Distillation]:
    """`Distillation` whose links must be among the `count` items offered."""

    class Checked(Distillation):
        @model_validator(mode="after")
        def _links(self) -> "Checked":
            for p in self.proposals:
                outside = [n for n in p.links if not 1 <= n <= count]
                if outside:
                    offered = f"1 to {count}" if count else "none (use [])"
                    raise ValueError(f"links must be items {offered}; {outside[0]} isn't one")
            return self

    Checked.__name__ = "Distillation"
    return Checked


def items_text(found: list[distill.Neighbour]) -> str:
    if not found:
        return "None yet."
    return "\n".join(f"{n}. {i.type}: {i.title} - {i.snippet}" for n, i in enumerate(found, 1))


@handler("distill_journal", uses_llm=True)
async def distill_journal(ctx: JobContext) -> dict[str, Any]:
    event_id = uuid.UUID(str(ctx.input["event_id"]))
    entry_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session:
        entry = await session.get(Node, entry_id)
        event = await session.get(Event, event_id)
        if entry is None or entry.deleted_at is not None or entry.type != "journal_entry":
            return {"skipped": "no entry"}
        if event is None or event.deleted_at is not None:
            return {"skipped": "request withdrawn"}
        if distill.answered(entry, event_id):
            return {"skipped": "answered"}
        text = (entry.body or "").strip()
        already = await distill.proposed_titles(session, entry_id)

    found: list[distill.Neighbour] = []
    proposals: list[distill.Proposed] = []
    if text:
        vector, model = await embed_query(latest(text, EMBED_CHARS))
        if vector is not None and model is not None:
            async with get_sessionmaker()() as session:
                found = await distill.neighbours(session, vector, model, skip={entry_id})
        variables = {
            "entry": latest(text, ENTRY_CHARS),
            "items": items_text(found),
            "already": "\n".join(f"- {t}" for t in already) or "Nothing yet.",
        }
        answer = await generate(
            ctx,
            prompts.load("distill_journal"),
            variables,
            checked_against(len(found)),
            private=True,  # a journal entry
        )
        proposals = [
            distill.Proposed(p.type, p.title, p.body, [found[n - 1].node_id for n in p.links])
            for p in answer.proposals
        ]

    async with get_sessionmaker()() as session, session.begin():
        entry = await session.get(Node, entry_id, with_for_update=True)
        if entry is None or entry.deleted_at is not None:
            return {"skipped": "no entry"}
        if distill.answered(entry, event_id):
            return {"skipped": "answered"}
        prompt = {k: v for k, v in ctx.prompt.items() if v} or None
        ids = await distill.save(session, entry, event_id, proposals, datetime.now(UTC), prompt)
    return {"proposals": [str(i) for i in ids], "offered": len(found)}
