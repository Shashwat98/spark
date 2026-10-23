"""`python -m app.worker`: the job worker (D-064). `just serve` and `just dev` start it."""

import asyncio
import contextlib
import logging

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models.ingest import EMBED_DIM
from app.services.ollama import ollama_reachable
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.runner import Worker

log = logging.getLogger("app.worker")


async def main() -> None:
    settings = get_settings()
    if settings.embed_dim is not None and settings.embed_dim != EMBED_DIM:
        log.warning(
            "EMBED_DIM in .env is %d but the chunks table holds %d dimensions (D-067).",
            settings.embed_dim,
            EMBED_DIM,
        )
    root = settings.ollama_root
    worker = Worker(get_sessionmaker(), lambda: ollama_reachable(root))
    log.info("Worker started; Ollama at %s", root)
    try:
        await worker.run_forever(asyncio.Event())
    finally:
        await get_engine().dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    # Ctrl+C cancels the running job, which goes back to the queue (Worker._run).
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main())
