"""`summarise_node`: map-reduce summaries of a long document (P2-08, ARCHITECTURE §6, D-074).

1. **Map:** each content chunk gets its own summary of at most three sentences, saved on
   the chunk as it's written, so a long document resumes where it stopped.
2. **Reduce:** the chunk summaries, in order and in groups that fit a small model's prompt,
   are summarised again until one summary of at most three sentences is left. It becomes
   the node's `summary` chunk and `metadata.summary` (what the graph shows).

Private nodes stay local (D-070). If the node is re-chunked meanwhile, the job starts over
on the new chunks. The embedding of the summary chunk is queued at the end.

A long document is summarised in slices: after SLICE_SECONDS of the map step, or as soon
as an interactive job is waiting (P2-10), the job yields (back to the queue at its own
priority), so a 400-page PDF at the lowest priority doesn't hold the worker for hours
while captures wait (D-075), and a question waits for one chunk at most.

A PDF's progress is kept on the node as `metadata.reading` (`{"page", "pages"}`, the page
being summarised), for the AI queue row ("Reading page 120 of 400") and the note page
(P2-09, D-075). It's removed when the summary is done.
"""

import time
import uuid
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints
from sqlalchemy import delete, select

from app.db import get_sessionmaker
from app.ingest.chunker import estimate_tokens, split_sentences
from app.llm import prompts
from app.llm.structured import generate_retrying
from app.models import Chunk, Node
from app.services import jobs as queue
from app.worker.handlers import JobContext, Yield, handler
from app.worker.tasks.chunk_node import embed_job, pdf_pages

MAX_SENTENCES = 3
REDUCE_GROUP_TOKENS = 1500  # a reduce prompt stays short for a small local model
MAX_RESTARTS = 3
SLICE_SECONDS = 120.0  # then other jobs may go first (about 3 chunks on this laptop)


def _at_most_three_sentences(text: str) -> str:
    if len(split_sentences(text)) > MAX_SENTENCES:
        raise ValueError(f"use at most {MAX_SENTENCES} sentences")
    return text


class Summary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=700),
        AfterValidator(_at_most_three_sentences),
    ]


async def _load(node_id: uuid.UUID) -> tuple[Node | None, list[Chunk]]:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        chunks = list(
            await session.scalars(
                select(Chunk)
                .where(Chunk.node_id == node_id, Chunk.kind == "content")
                .order_by(Chunk.seq)
            )
        )
        return node, chunks


def _groups(summaries: list[str]) -> list[list[str]]:
    groups: list[list[str]] = [[]]
    size = 0
    for summary in summaries:
        tokens = estimate_tokens(summary)
        if groups[-1] and size + tokens > REDUCE_GROUP_TOKENS:
            groups.append([])
            size = 0
        groups[-1].append(summary)
        size += tokens
    return groups


def first_page(chunk: Chunk) -> int | None:
    locator = chunk.locator or {}
    if "page" in locator:
        return int(locator["page"])
    if "pages" in locator:
        return int(locator["pages"][0])
    return None


async def _someone_waiting() -> bool:
    """An interactive job (a search, a question) is waiting: yield to it (P2-10)."""
    async with get_sessionmaker()() as session:
        return await queue.interactive_waiting(session)


async def _set_reading(node_id: uuid.UUID, reading: dict[str, int] | None) -> None:
    """Record (or, with None, clear) which page of a PDF is being summarised."""
    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, node_id, with_for_update=True)
        if node is None or node.metadata_.get("reading") == reading:
            return
        metadata = {k: v for k, v in node.metadata_.items() if k != "reading"}
        if reading is not None:
            metadata["reading"] = reading
        node.metadata_ = metadata  # server-owned; updated_at stays the person's


async def _reduce(ctx: JobContext, title: str, summaries: list[str], private: bool) -> str:
    prompt = prompts.load("summary_reduce")
    while len(summaries) > 1:
        reduced = []
        for group in _groups(summaries):
            if len(group) == 1:
                reduced.append(group[0])
                continue
            numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(group, start=1))
            out = await generate_retrying(
                ctx, prompt, {"title": title, "summaries": numbered}, Summary, private=private
            )
            reduced.append(out.summary)
        summaries = reduced
    return summaries[0]


@handler("summarise_node", uses_llm=True)
async def summarise_node(ctx: JobContext) -> dict[str, Any]:
    node_id = uuid.UUID(str(ctx.input["node_id"]))
    map_prompt = prompts.load("chunk_summary")
    started = time.monotonic()
    for _ in range(MAX_RESTARTS):
        node, chunks = await _load(node_id)
        if node is None or node.deleted_at is not None:
            return {"skipped": "deleted"}
        if len(chunks) < 2:
            return {"skipped": "short"}  # a short text is its own summary
        chunked = node.metadata_.get("chunked", {}).get("sha256")
        pages = pdf_pages(node)

        restarted = False
        mapped = 0
        for chunk in chunks:
            if chunk.summary:
                continue  # done before a restart or an earlier slice
            if mapped and (
                time.monotonic() - started > SLICE_SECONDS or await _someone_waiting()
            ):  # one chunk at least, then make way
                summarised = sum(1 for c in chunks if c.summary) + mapped
                raise Yield(f"{summarised} of {len(chunks)} parts summarised")
            page = first_page(chunk)
            if pages and page is not None:
                await _set_reading(node_id, {"page": page, "pages": pages})
            section = " › ".join((chunk.locator or {}).get("heading_path", [])) or "—"
            out = await generate_retrying(
                ctx,
                map_prompt,
                {"title": node.title, "section": section, "text": chunk.text},
                Summary,
                private=node.private,
            )
            async with get_sessionmaker()() as session, session.begin():
                current = await session.get(Chunk, chunk.id)
                if current is None:  # re-chunked meanwhile: start over on the new chunks
                    restarted = True
                    break
                current.summary = out.summary
            mapped += 1
        if restarted:
            continue

        summaries = [c.summary for c in (await _load(node_id))[1] if c.summary]
        final = await _reduce(ctx, node.title, summaries, node.private)

        async with get_sessionmaker()() as session, session.begin():
            fresh = await session.get(Node, node_id, with_for_update=True)
            if fresh is None or fresh.deleted_at is not None:
                return {"skipped": "deleted"}
            if fresh.metadata_.get("chunked", {}).get("sha256") != chunked:
                continue  # re-chunked while reducing
            await session.execute(
                delete(Chunk).where(Chunk.node_id == node_id, Chunk.kind == "summary")
            )
            session.add(
                Chunk(
                    node_id=node_id,
                    kind="summary",
                    seq=0,
                    text=final,
                    token_count=estimate_tokens(final),
                )
            )
            done = {k: v for k, v in fresh.metadata_.items() if k != "reading"}
            fresh.metadata_ = done | {"summary": final}
            await queue.enqueue(session, embed_job(node_id))
        return {"chunks": len(chunks), "summary": final}
    return {"skipped": "kept changing"}
