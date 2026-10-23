"""Structured output: schema-constrained JSON → Pydantic validation (ARCHITECTURE §7).

`generate` is how a job handler asks the LLM for anything it stores. The model's answer
is constrained by the output model's JSON schema, then validated by the same model, so
every stored LLM output is Pydantic-validated (CLAUDE.md). An answer that still doesn't
validate raises InvalidOutput: the worker retries the job once with the error in
`ctx.previous_error`, which the prompt passes back to the model, then parks it (D-069).
"""

from dataclasses import replace

from pydantic import BaseModel, ValidationError

from app.llm import client
from app.llm.prompts import Prompt
from app.llm.router import LlmNotConfigured, route
from app.worker.handlers import InvalidOutput, JobContext, Park

MAX_ERRORS_SHOWN = 3
MAX_ANSWER_SHOWN = 300


def describe(exc: ValidationError, raw: str) -> str:
    """A short, model-readable account of what was wrong with an answer."""
    problems = "; ".join(
        f"{'.'.join(str(p) for p in err['loc']) or 'answer'}: {err['msg']}"
        for err in exc.errors()[:MAX_ERRORS_SHOWN]
    )
    answer = raw if len(raw) <= MAX_ANSWER_SHOWN else raw[:MAX_ANSWER_SHOWN] + "…"
    return f"{problems}. The answer was: {answer}"


async def generate[Output: BaseModel](
    ctx: JobContext,
    prompt: Prompt,
    variables: dict[str, str],
    output: type[Output],
    *,
    private: bool,
) -> Output:
    try:
        chosen = route(prompt.task, private=private)
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc
    ctx.record_prompt(prompt.task, prompt.version_label, chosen.model)
    raw = await client.chat_json(
        chosen,
        prompt.messages(variables, ctx.previous_error),
        output.model_json_schema(),
        name=output.__name__,
        temperature=prompt.temperature,
        max_tokens=prompt.max_tokens,
    )
    try:
        return output.model_validate_json(raw)
    except ValidationError as exc:
        raise InvalidOutput(describe(exc, raw)) from exc


async def generate_retrying[Output: BaseModel](
    ctx: JobContext,
    prompt: Prompt,
    variables: dict[str, str],
    output: type[Output],
    *,
    private: bool,
) -> Output:
    """`generate`, retried once at once with the error, for one step among many (a chunk of
    a long document): one awkward step shouldn't use up the whole job's retry. If it fails
    again, InvalidOutput goes to the worker's own retry as usual."""
    try:
        return await generate(ctx, prompt, variables, output, private=private)
    except InvalidOutput as exc:
        retry = replace(ctx, previous_error=f"The output didn't validate: {exc}")
        try:
            return await generate(retry, prompt, variables, output, private=private)
        finally:
            ctx.prompt = retry.prompt
