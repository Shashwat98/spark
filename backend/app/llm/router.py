"""Which provider and model runs a task (ARCHITECTURE §7).

Everything runs on the local Ollama by default. A task can be moved to an external
OpenAI-compatible API in `LLM_ROUTES`, but **private content never leaves the laptop**
(CLAUDE.md): a private request on an external route is sent to the local model instead,
and `check_route` refuses any private request bound for a host that isn't this machine.
The client calls `check_route` again just before sending, so a hand-built route can't
slip past either.
"""

import ipaddress
import logging
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit

from app.config import Settings, get_settings

log = logging.getLogger(__name__)

Kind = Literal["chat", "embed"]


class PrivateRoutingError(RuntimeError):
    """A private request was about to go somewhere other than this laptop."""


class LlmNotConfigured(RuntimeError):
    """No model is set for this task (LLM_MODEL / EMBED_MODEL in .env)."""


@dataclass(frozen=True)
class Route:
    task: str
    provider: Literal["local", "external"]
    base_url: str
    api_key: str
    model: str
    private: bool

    @property
    def is_local(self) -> bool:
        return self.provider == "local" and is_loopback(self.base_url)


def is_loopback(url: str) -> bool:
    """True if the URL's host is this machine (localhost or a loopback address)."""
    host = urlsplit(url).hostname or ""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def check_route(route: Route) -> None:
    if route.private and not route.is_local:
        raise PrivateRoutingError(
            f"Private content for {route.task} can't go to {route.base_url}; "
            "it only runs on this laptop."
        )


def route(
    task: str, *, private: bool, kind: Kind = "chat", settings: Settings | None = None
) -> Route:
    """The route for one request. `private` has no default: every caller decides."""
    s = settings or get_settings()
    configured = s.llm_routes.get(task)
    default_model = s.embed_model if kind == "embed" else s.llm_model

    def local(model: str | None) -> Route:
        if not model:
            name = "EMBED_MODEL" if kind == "embed" else "LLM_MODEL"
            raise LlmNotConfigured(f"Set {name} in the laptop's .env to run {task}.")
        return Route(task, "local", s.ollama_base_url, "ollama", model, private)

    if configured is None or configured.provider == "local":
        chosen = local((configured.model if configured else None) or default_model)
    elif private:
        log.info("Kept private %s on the local model instead of its external route", task)
        chosen = local(default_model)
    else:
        if not (s.llm_external_base_url and s.llm_external_api_key and configured.model):
            raise LlmNotConfigured(
                f"{task} is routed externally; set LLM_EXTERNAL_BASE_URL, "
                "LLM_EXTERNAL_API_KEY and the route's model."
            )
        chosen = Route(
            task,
            "external",
            s.llm_external_base_url,
            s.llm_external_api_key.get_secret_value(),
            configured.model,
            private,
        )
    check_route(chosen)
    return chosen
