"""`link_suggest`: suggest links for a node from its nearest neighbours (P2-11, D-077).

Queued once a node's chunks are embedded (`embed_node`), and by the worker's sweep for
nodes embedded before this existed. ARCHITECTURE §8:

1. **Candidates** (`services/suggestions.candidates`, plain SQL): the nearest other nodes
   by chunk similarity, not yet paired with this one. None: done, without a model call.
2. **Judge:** one call for all of them (prompt `link_judge`): related or not, the edge
   type, how strongly, and a one-line reason. Every candidate must be judged exactly once.
3. **Save:** every verdict is recorded (a pair is judged once), and the best related ones
   become `suggested` edges that fade after 30 days.

Private notes keep the request on the laptop (D-070).
"""

import uuid
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.router import LlmNotConfigured, route
from app.llm.structured import generate
from app.models import Node
from app.services import suggestions
from app.worker.handlers import InvalidOutput, JobContext, Park, handler


def _one_line(text: str) -> str:
    return " ".join(text.split())


class JudgedItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int = Field(ge=1)
    reason: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=3, max_length=200),
        AfterValidator(_one_line),
    ]
    related: bool
    type: Literal["relates_to", "extends", "contradicts"]
    strength: Literal["strong", "some", "weak"]


class LinkJudgement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verdicts: list[JudgedItem]


def numbered(candidates: list[suggestions.Candidate]) -> str:
    return "\n\n".join(
        f'{i}. ({c.type}) {c.title}\n"""\n{c.snippet}\n"""' for i, c in enumerate(candidates, 1)
    )


def match(
    judgement: LinkJudgement, candidates: list[suggestions.Candidate]
) -> list[suggestions.Verdict]:
    """Pair each verdict with its candidate; every candidate judged exactly once."""
    numbers = [v.n for v in judgement.verdicts]
    expected = list(range(1, len(candidates) + 1))
    if sorted(numbers) != expected:
        missing = sorted(set(expected) - set(numbers))
        extra = sorted({n for n in numbers if n not in expected or numbers.count(n) > 1})
        raise InvalidOutput(
            f"Judge every numbered item exactly once (1 to {len(candidates)}). "
            f"Missing: {missing or 'none'}; wrong or repeated: {extra or 'none'}."
        )
    return [
        suggestions.Verdict(
            candidate=candidates[v.n - 1],
            related=v.related,
            edge_type=v.type,
            strength=v.strength,
            reason=v.reason,
        )
        for v in sorted(judgement.verdicts, key=lambda v: v.n)
    ]


@handler("link_suggest", uses_llm=True)
async def link_suggest(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    try:
        embedder = route("embed", private=True, kind="embed")
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc

    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        if node is None or not suggestions.suggestable(node):
            return {"skipped": "not suggestable"}
        found = await suggestions.candidates(session, node, embedder.model)
        if not found:
            return {"candidates": 0, "suggested": 0}
        variables = {
            "type": node.type,
            "title": node.title,
            "text": await suggestions.subject_text(session, node),
            "candidates": numbered(found),
        }
        private = node.private or any(c.private for c in found)

    judgement = await generate(
        ctx, prompts.load("link_judge"), variables, LinkJudgement, private=private
    )
    verdicts = match(judgement, found)

    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id)
        if node is None or not suggestions.suggestable(node):
            return {"skipped": "not suggestable"}
        edges = await suggestions.save_verdicts(session, node, verdicts, ctx.prompt, ctx.job_id)
    return {
        "candidates": len(found),
        "related": sum(v.related for v in verdicts),
        "suggested": len(edges),
        "edges": [str(e.id) for e in edges],
    }
