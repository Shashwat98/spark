"""`search`: hybrid search over your notes (P2-10, D-076). Interactive (priority 10).

Embedding the query is an Ollama call, so search is a job like any other model work (no
model call in a request handler): the worker embeds the query with the embedding model's
query prefix, then `services.search.hybrid` ranks chunks by full text and by vector. The
query is treated as private, so it never leaves the laptop. With no embedding model set
up, it's full text alone.
"""

from typing import Any

from app.db import get_sessionmaker
from app.llm import client
from app.llm.embeddings import query_prefix
from app.llm.router import LlmNotConfigured, route
from app.services.search import hybrid
from app.worker.handlers import JobContext, handler

DEFAULT_LIMIT = 10


async def embed_query(text: str) -> tuple[list[float] | None, str | None]:
    """The query's vector and the model that made it; (None, None) without an embedder."""
    try:
        chosen = route("embed", private=True, kind="embed")
    except LlmNotConfigured:
        return None, None
    vectors = await client.embed(chosen, [f"{query_prefix(chosen.model)}{text}"])
    return vectors[0], chosen.model


@handler("search", uses_llm=True)
async def search(ctx: JobContext) -> dict[str, Any]:
    query = str(ctx.input["q"]).strip()
    limit = int(ctx.input.get("limit") or DEFAULT_LIMIT)
    vector, model = await embed_query(query)
    ctx.prompt = {"prompt_name": None, "prompt_version": None, "model": model}
    async with get_sessionmaker()() as session:
        hits = await hybrid(session, query, vector, model, limit=limit)
    return {"query": query, "vector": vector is not None, "results": [h.as_json() for h in hits]}
