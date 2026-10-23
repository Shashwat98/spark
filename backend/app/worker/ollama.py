"""Is Ollama answering? Checked before the worker claims LLM jobs (ARCHITECTURE §5)."""

import logging

import httpx

log = logging.getLogger(__name__)

CHECK_TIMEOUT_SECONDS = 3.0


async def ollama_reachable(root: str) -> bool:
    """True if `GET {root}/api/tags` answers 200 within a few seconds."""
    try:
        async with httpx.AsyncClient(timeout=CHECK_TIMEOUT_SECONDS) as client:
            response = await client.get(f"{root}/api/tags")
    except httpx.HTTPError as exc:
        log.info("Ollama isn't answering at %s: %s", root, exc)
        return False
    return response.status_code == 200
