"""`llm_check`: say what a short text is about. The LLM layer's end-to-end check (P2-04).

Run it against the real Ollama with `uv run python scripts/llm_smoke.py`.
"""

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.llm import prompts
from app.llm.structured import generate
from app.worker.handlers import JobContext, handler


class LlmCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


@handler("llm_check", uses_llm=True)
async def llm_check(ctx: JobContext) -> dict[str, Any]:
    # Unknown text is treated as private unless the caller says otherwise.
    private = bool(ctx.input.get("private", True))
    answer = await generate(
        ctx, prompts.load("llm_check"), {"text": str(ctx.input["text"])}, LlmCheck, private=private
    )
    return answer.model_dump()
