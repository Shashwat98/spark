"""`radar_match`: judge new papers against one idea (P2-13, D-079).

Queued by `radar_fetch` for each idea it searched for. The radar papers found for this
idea, closest to its research form by embedding (`services/radar.candidates`), go to the
judge in one call (prompt `radar_judge`): for each, whether it bears on the idea, how
strongly, and the one-line reason the person reads under "Matches your idea". The best
related one becomes a research match (`services/radar.save_matches`); every verdict is
recorded, so a paper is judged against an idea only once.

No candidates (no new papers, or none close enough): done, without a model call.
"""

import uuid
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.router import LlmNotConfigured, route
from app.llm.structured import generate
from app.models import Node
from app.services import radar, research_forms
from app.worker.handlers import InvalidOutput, JobContext, Park, handler

ABSTRACT_CHARS = 900


def _one_line(text: str) -> str:
    return " ".join(text.split())


class PaperVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int = Field(ge=1)
    reason: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=3, max_length=220),
        AfterValidator(_one_line),
    ]
    related: bool
    strength: Literal["strong", "some", "weak"]


class RadarJudgement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verdicts: list[PaperVerdict]


def numbered(found: list[radar.Candidate]) -> str:
    def clip(text: str) -> str:
        return text if len(text) <= ABSTRACT_CHARS else text[: ABSTRACT_CHARS - 1] + "…"

    return "\n\n".join(
        f'{i}. {c.title}{f" ({c.year})" if c.year else ""}\n"""\n{clip(c.abstract)}\n"""'
        for i, c in enumerate(found, 1)
    )


def match(judgement: RadarJudgement, found: list[radar.Candidate]) -> list[radar.Verdict]:
    numbers = sorted(v.n for v in judgement.verdicts)
    if numbers != list(range(1, len(found) + 1)):
        raise InvalidOutput(
            f"Judge every numbered paper exactly once (1 to {len(found)}); got {numbers}."
        )
    return [
        radar.Verdict(found[v.n - 1], v.related, v.strength, v.reason)
        for v in sorted(judgement.verdicts, key=lambda v: v.n)
    ]


def form_lines(form: dict[str, Any]) -> str:
    lines = [f"Core question: {form.get('core_question', '')}"]
    if form.get("terms"):
        lines.append("Technical terms: " + ", ".join(form["terms"]))
    if form.get("subfields"):
        lines.append("Subfields: " + ", ".join(form["subfields"]))
    return "\n".join(lines)


@handler("radar_match", uses_llm=True)
async def radar_match(ctx: JobContext) -> dict[str, Any]:
    idea_id = uuid.UUID(str(ctx.input["node_id"]))
    try:
        embedder = route("embed", private=True, kind="embed")
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc

    async with get_sessionmaker()() as session:
        idea = await session.get(Node, idea_id)
        if idea is None or idea.deleted_at is not None or idea.type != "idea":
            return {"skipped": "not an idea"}
        form = idea.metadata_.get(research_forms.KEY)
        if not form:
            return {"skipped": "no research form"}
        found = await radar.candidates(session, idea, embedder.model)
        if not found:
            return {"candidates": 0, "matches": 0}
        variables = {
            "title": idea.title,
            "idea": (idea.body or idea.title).strip()[:1500],
            "form": form_lines(form),
            "papers": numbered(found),
        }
        private = idea.private

    judgement = await generate(
        ctx, prompts.load("radar_judge"), variables, RadarJudgement, private=private
    )
    verdicts = match(judgement, found)

    async with get_sessionmaker()() as session, session.begin():
        idea = await session.get(Node, idea_id)
        if idea is None or idea.deleted_at is not None or idea.type != "idea":
            return {"skipped": "not an idea"}
        edges = await radar.save_matches(session, idea, verdicts, ctx.prompt, ctx.job_id)
    return {
        "candidates": len(found),
        "related": sum(v.related for v in verdicts),
        "matches": len(edges),
        "edges": [str(e.id) for e in edges],
    }
