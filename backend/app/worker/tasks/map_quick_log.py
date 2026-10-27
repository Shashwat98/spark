"""`map_quick_log`: read a quick log into proposed metric logs (P2-21, D-087).

Queued when a `quick_log` event syncs (priority 50, ARCHITECTURE §4). The model gets the
person's metrics, numbered, and the quick log's text, and returns at most three
`{metric, value}` pairs (prompt `map_quick_log`). Each pair must name a metric it was
given, once, with a value that fits that metric's type (`services/quick_logs.as_log_value`,
the same check as any log); otherwise it's retried once with the error (D-069). The pairs
are written as proposed logs, never confirmed ones.

Quick logs are personal: the request stays on the laptop (D-070). A quick log already
read, deleted since, or with no metrics to map to is skipped without the model.
"""

import uuid
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.structured import generate
from app.models import Event
from app.services import quick_logs
from app.services.errors import Invalid
from app.worker.handlers import JobContext, handler

TEXT_CHARS = 600


class MappedValue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric: int
    value: bool | int | float | str


class QuickLogMapping(BaseModel):
    model_config = ConfigDict(extra="forbid")

    logs: Annotated[list[MappedValue], Field(max_length=3)]


def checked_against(choices: list[quick_logs.Choice]) -> type[QuickLogMapping]:
    """`QuickLogMapping` whose metrics are among those offered, once each, with values that
    fit their type."""

    class Checked(QuickLogMapping):
        @model_validator(mode="after")
        def _fits(self) -> "Checked":
            seen: set[int] = set()
            for log in self.logs:
                if not 1 <= log.metric <= len(choices):
                    raise ValueError(f"metric must be 1 to {len(choices)}; {log.metric} isn't one")
                if log.metric in seen:
                    raise ValueError(f"metric {log.metric} appears twice; give one value each")
                seen.add(log.metric)
                try:
                    quick_logs.as_log_value(choices[log.metric - 1].metric, log.value)
                except Invalid as exc:
                    raise ValueError(f"metric {log.metric}: {exc.detail}") from exc
            return self

    Checked.__name__ = "QuickLogMapping"
    return Checked


@handler("map_quick_log", uses_llm=True)
async def map_quick_log(ctx: JobContext) -> dict[str, Any]:
    event_id = uuid.UUID(str(ctx.input["event_id"]))
    async with get_sessionmaker()() as session:
        quick_log = await session.get(Event, event_id)
        if quick_log is None or quick_log.deleted_at is not None or quick_log.kind != "quick_log":
            return {"skipped": "no quick log"}
        if await quick_logs.already_mapped(session, event_id):
            return {"skipped": "already read"}
        choices = await quick_logs.metrics_for(session, quick_log)
        text = (quick_log.value_text or "").strip()[:TEXT_CHARS]
    if not choices or not text:
        return {"skipped": "nothing to map to" if text else "empty", "proposed": []}

    variables = {
        "metrics": "\n".join(f"{n}. {quick_logs.describe(c)}" for n, c in enumerate(choices, 1)),
        "text": text,
    }
    answer = await generate(
        ctx, prompts.load("map_quick_log"), variables, checked_against(choices), private=True
    )
    proposals = []
    for log in answer.logs:
        metric = choices[log.metric - 1].metric
        try:
            value_num, value_text = quick_logs.as_log_value(metric, log.value)
        except (Invalid, ValidationError):  # already checked; never write what doesn't fit
            continue
        proposals.append(quick_logs.Proposed(metric, value_num, value_text))

    async with get_sessionmaker()() as session, session.begin():
        quick_log = await session.get(Event, event_id, with_for_update=True)
        if quick_log is None or quick_log.deleted_at is not None:
            return {"skipped": "no quick log"}
        if await quick_logs.already_mapped(session, event_id):
            return {"skipped": "already read"}
        ids = await quick_logs.propose(session, quick_log, proposals)
    return {"proposed": [str(i) for i in ids]}
