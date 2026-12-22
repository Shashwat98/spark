"""One OpenAI-compatible client for every provider (ARCHITECTURE §7, D-062).

Only the worker calls these (no LLM call in a request handler, CLAUDE.md). Errors are
turned into the worker's outcomes: an unreachable or overloaded provider is Transient
(retried with backoff), a model that isn't there is Park (needs a person).

Local models run with thinking off (`reasoning_effort="none"`): measured in P2-04,
qwen3.5 otherwise spends its whole token budget thinking and answers nothing.
"""

from collections.abc import AsyncIterator
from typing import Any, cast

import openai
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.llm.router import Route, check_route
from app.worker.handlers import InvalidOutput, Park, Transient

# Generous: a long prompt on this CPU reads at ~40 tokens a second (docs/evals/baseline.md).
TIMEOUT = openai.Timeout(900.0, connect=5.0)

_clients: dict[tuple[str, str], AsyncOpenAI] = {}
_transport: Any = None  # an httpx2 transport (openai 3.x's HTTP library), tests only


def use_transport(transport: Any) -> None:
    """Tests: send every request through this transport (None restores the network)."""
    global _transport
    _transport = transport
    _clients.clear()


def get_client(route: Route) -> AsyncOpenAI:
    key = (route.base_url, route.api_key)
    if key not in _clients:
        http = openai.DefaultAsyncHttpxClient(transport=_transport) if _transport else None
        _clients[key] = AsyncOpenAI(
            base_url=route.base_url,
            api_key=route.api_key,
            max_retries=0,  # the job queue retries (D-069)
            timeout=TIMEOUT,
            http_client=http,
        )
    return _clients[key]


async def chat_json(
    route: Route,
    messages: list[dict[str, str]],
    schema: dict[str, Any],
    *,
    name: str,
    temperature: float = 0.0,
    max_tokens: int | None = None,
) -> str:
    """Ask for one JSON answer constrained by `schema`; returns the raw JSON text."""
    check_route(route)  # again, right before anything leaves the process
    try:
        response = await get_client(route).chat.completions.create(
            model=route.model,
            messages=cast(list[ChatCompletionMessageParam], messages),
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "schema": schema, "strict": True},
            },
            reasoning_effort="none" if route.is_local else openai.omit,
            stream=False,
        )
    except openai.NotFoundError as exc:
        raise Park(f"{route.model} isn't available at {route.base_url}: pull it first.") from exc
    except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as exc:
        raise Transient(f"{type(exc).__name__}: {exc}") from exc
    content: str | None = response.choices[0].message.content if response.choices else None
    if not content:
        raise InvalidOutput("The model returned no answer.")
    return content


async def chat_json_stream(
    route: Route,
    messages: list[dict[str, str]],
    schema: dict[str, Any],
    *,
    name: str,
    temperature: float = 0.0,
    max_tokens: int | None = None,
) -> AsyncIterator[str]:
    """`chat_json`, streamed: the raw JSON text piece by piece, so an interactive job can show
    part of the answer while it's written (the goal conversation, P3-04). Validate the whole
    text once it's done."""
    check_route(route)
    try:
        stream = await get_client(route).chat.completions.create(
            model=route.model,
            messages=cast(list[ChatCompletionMessageParam], messages),
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "schema": schema, "strict": True},
            },
            reasoning_effort="none" if route.is_local else openai.omit,
            stream=True,
        )
        async for event in stream:
            if event.choices and event.choices[0].delta.content:
                yield event.choices[0].delta.content
    except openai.NotFoundError as exc:
        raise Park(f"{route.model} isn't available at {route.base_url}: pull it first.") from exc
    except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as exc:
        raise Transient(f"{type(exc).__name__}: {exc}") from exc


async def chat_stream(
    route: Route,
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.0,
    max_tokens: int | None = None,
) -> AsyncIterator[str]:
    """Stream a plain-text answer, piece by piece (chat with notes, P2-10)."""
    check_route(route)
    try:
        stream = await get_client(route).chat.completions.create(
            model=route.model,
            messages=cast(list[ChatCompletionMessageParam], messages),
            temperature=temperature,
            max_tokens=max_tokens,
            reasoning_effort="none" if route.is_local else openai.omit,
            stream=True,
        )
        async for event in stream:
            if event.choices and event.choices[0].delta.content:
                yield event.choices[0].delta.content
    except openai.NotFoundError as exc:
        raise Park(f"{route.model} isn't available at {route.base_url}: pull it first.") from exc
    except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as exc:
        raise Transient(f"{type(exc).__name__}: {exc}") from exc


async def embed(route: Route, inputs: list[str]) -> list[list[float]]:
    """Embed a batch of texts (prefixes, if the model wants them, are the caller's)."""
    check_route(route)
    try:
        response = await get_client(route).embeddings.create(model=route.model, input=inputs)
    except openai.NotFoundError as exc:
        raise Park(f"{route.model} isn't available at {route.base_url}: pull it first.") from exc
    except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as exc:
        raise Transient(f"{type(exc).__name__}: {exc}") from exc
    return [item.embedding for item in sorted(response.data, key=lambda d: d.index)]
