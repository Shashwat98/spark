"""Fetching the pages people share, safely (P2-07, D-073).

- Only http(s), and never an address on this machine or the local network: every hop,
  redirects included, is resolved and refused if it's loopback, private, link-local or
  otherwise not public. A shared link can't make the laptop talk to its own Ollama or
  Postgres.
- A size cap (bodies are streamed and cut off), a timeout, and a descriptive User-Agent
  with RADAR_CONTACT_EMAIL when it's set (ARCHITECTURE §8).
- The outcome is a FetchError subclass the caller turns into a worker outcome or a quiet
  empty preview.
"""

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import httpx

from app.config import get_settings

MAX_REDIRECTS = 5

_transport: httpx.AsyncBaseTransport | None = None


def use_transport(transport: httpx.AsyncBaseTransport | None) -> None:
    """Tests: send every fetch through this transport (None restores the network)."""
    global _transport
    _transport = transport


class FetchError(Exception):
    """Base: the message says what happened, in words a person can act on."""


class Unsafe(FetchError):
    """Not a public web address."""


class Gone(FetchError):
    """The page doesn't exist (404, 410)."""


class Refused(FetchError):
    """The site said no (401, 403, other 4xx)."""


class Unreachable(FetchError):
    """Network trouble, a timeout, or the site's own trouble (429, 5xx): worth retrying."""


class RateLimited(Unreachable):
    """The site asked Spark to slow down (429)."""


@dataclass(frozen=True)
class Fetched:
    url: str  # after redirects
    content_type: str  # lower case, without parameters
    body: bytes
    truncated: bool


def user_agent() -> str:
    contact = get_settings().radar_contact_email
    return f"Spark/0.1 (personal research notes{'; ' + contact if contact else ''})"


async def check_public(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise Unsafe("Only web addresses (http or https) can be read.")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(
            parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)
        )
    except socket.gaierror as exc:
        raise Unreachable(f"{parts.hostname} couldn't be found.") from exc
    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if not address.is_global:
            raise Unsafe(f"{parts.hostname} isn't a public address, so Spark won't read it.")


async def fetch(
    url: str, *, max_bytes: int, seconds: float, headers: dict[str, str] | None = None
) -> Fetched:
    """GET a public page, following up to 5 redirects, reading at most `max_bytes`.
    `headers` add to (or replace) the defaults, e.g. an API key."""
    headers = {
        "User-Agent": user_agent(),
        "Accept": "text/html,text/plain,*/*;q=0.5",
    } | (headers or {})
    async with httpx.AsyncClient(
        timeout=seconds, follow_redirects=False, transport=_transport
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            await check_public(url)
            try:
                async with client.stream("GET", url, headers=headers) as response:
                    if response.is_redirect:
                        url = urljoin(url, response.headers.get("location", ""))
                        continue
                    _raise_for(response.status_code)
                    body = bytearray()
                    truncated = False
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > max_bytes:
                            del body[max_bytes:]
                            truncated = True
                            break
                    kind = response.headers.get("content-type", "").split(";")[0].strip()
                    return Fetched(str(response.url), kind.lower(), bytes(body), truncated)
            except httpx.TimeoutException as exc:
                raise Unreachable("The site took too long to answer.") from exc
            except httpx.TransportError as exc:
                raise Unreachable(f"Couldn't reach the site: {exc}") from exc
    raise Unreachable("The address redirects too many times.")


def _raise_for(status: int) -> None:
    if status < 400:
        return
    if status in (404, 410):
        raise Gone(f"The page is gone ({status}).")
    if status == 429:
        raise RateLimited("The site asked Spark to slow down (429).")
    if status >= 500:
        raise Unreachable(f"The site is busy or having trouble ({status}).")
    raise Refused(f"The site didn't let Spark read it ({status}).")
