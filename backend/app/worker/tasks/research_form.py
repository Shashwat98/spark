"""`research_form`: rewrite an idea in research language (P2-12, ARCHITECTURE §8, D-078).

Queued by `chunk_node` for an idea with no form, or whose text changed since Spark wrote
its form, and by the worker's sweep for ideas from before P2-12. The model gives the
idea's core question, 5–15 technical terms, 1–5 likely subfields and 2–3 search queries
(prompt `research_form`). The form goes into `metadata.research_form`, and its chunk and
radar queries are rebuilt from it (`services/research_forms.apply`).

A form the person edited is theirs: this job leaves it alone. If the idea changed, or the
person edited the form, while the model was writing, the answer is dropped.

Private ideas stay on the laptop for the writing (D-070); their queries may still be sent
to the radar later (the owner's choice, D-078).
"""

import uuid
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.db import get_sessionmaker
from app.ingest.text import node_text
from app.llm import prompts
from app.llm.structured import generate
from app.models import Node
from app.services import research_forms
from app.worker.handlers import JobContext, handler

IDEA_CHARS = 3000  # ideas are short; a long one is cut (its summary is used if it has one)

Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]


def _query_words(query: str) -> str:
    words = len(query.split())
    if not 2 <= words <= 12:
        raise ValueError(f"a search query should be 2 to 12 words, not {words}")
    return query


Query = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=120),
    AfterValidator(_query_words),
]


def _no_repeats(items: list[str]) -> list[str]:
    if len({item.casefold() for item in items}) != len(items):
        raise ValueError("each item should appear once")
    return items


class ResearchForm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    core_question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=10, max_length=300)
    ]
    terms: Annotated[list[Term], Field(min_length=5, max_length=15), AfterValidator(_no_repeats)]
    subfields: Annotated[list[Term], Field(min_length=1, max_length=5), AfterValidator(_no_repeats)]
    queries: Annotated[list[Query], Field(min_length=2, max_length=3), AfterValidator(_no_repeats)]


def idea_text(node: Node, text: str) -> str:
    summary = node.metadata_.get("summary")
    if len(text) > IDEA_CHARS and isinstance(summary, str) and summary.strip():
        return summary
    return text if len(text) <= IDEA_CHARS else text[: IDEA_CHARS - 1] + "…"


@handler("research_form", uses_llm=True)
async def research_form(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        if node is None:
            return {"skipped": "deleted"}
        text = str(await node_text(session, node))
        if not research_forms.needs_form(node, text):
            return {"skipped": "not needed"}
        variables = {"title": node.title, "text": idea_text(node, text)}
        private = node.private

    form = await generate(
        ctx, prompts.load("research_form"), variables, ResearchForm, private=private
    )

    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id, with_for_update=True)
        if node is None:
            return {"skipped": "deleted"}
        now_text = str(await node_text(session, node))
        if now_text != text or not research_forms.needs_form(node, now_text):
            return {"skipped": "changed"}  # edited meanwhile: its own job (or the person) wins
        metadata = {k: v for k, v in node.metadata_.items() if k != research_forms.REQUESTED}
        node.metadata_ = metadata | {
            research_forms.KEY: research_forms.stamp(form.model_dump(), text, ctx.prompt)
        }  # server-owned; updated_at stays the person's
        await session.flush()
        await research_forms.apply(session, node)
    return {"terms": len(form.terms), "queries": form.queries}
