"""`sketch_trackers`: Spark's tracker sketch from a sentence (P2-22, D-088). Interactive.

Queued by `POST /trackers/propose`; the app polls the job. The model gets the sentence and
the person's existing area names, and answers with areas → trackers → metrics (prompt
`sketch_trackers`). It's validated with the same rules as a hand-made tracker
(`services/sketch.Drafted`) and retried once with the error (D-069), then turned into the
stored shape. Nothing is written to the tracking tables: the device keeps the sketch.

What someone wants to track is personal: always the local model (D-070).
"""

from typing import Any

from sqlalchemy import select

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.structured import generate
from app.models import Area
from app.services import sketch
from app.worker.handlers import JobContext, handler


@handler("sketch_trackers", uses_llm=True)
async def sketch_trackers(ctx: JobContext) -> dict[str, Any]:
    text = str(ctx.input["text"]).strip()
    async with get_sessionmaker()() as session:
        areas = list(
            await session.scalars(
                select(Area).where(Area.deleted_at.is_(None), Area.archived_at.is_(None))
            )
        )
    existing = {a.name.casefold(): a.id for a in areas}
    variables = {"text": text, "areas": ", ".join(a.name for a in areas) or "none yet"}
    drafted = await generate(
        ctx, prompts.load("sketch_trackers"), variables, sketch.Drafted, private=True
    )
    return {"sketch": sketch.stored(drafted, existing).model_dump(mode="json")}
