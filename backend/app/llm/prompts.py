"""Prompt files: `prompts/<task>/v<N>.md` (ARCHITECTURE §7).

A prompt file is YAML front matter, then a `## system` and a `## user` section:

    ---
    task: llm_check
    version: 1
    temperature: 0
    max_tokens: 120
    ---
    ## system
    You read a short text and say what it's about.
    ## user
    $text

Variables are `$name` (string.Template), so JSON braces in a prompt need no escaping.
A released version is never edited; a change is a new `v<N+1>.md`.
`prompts/released.json` holds each released file's hash, and a test fails if one changes
(`scripts/release_prompts.py` adds new files to it).
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from string import Template
from typing import Any

import yaml

PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"
_FILE = re.compile(r"^v(\d+)\.md$")
_SECTION = re.compile(r"^## (system|user)\s*$", re.MULTILINE)

RETRY_NOTE = (
    "\n\nYour previous answer couldn't be used: $error\n"
    "Answer again, following the JSON schema exactly."
)


class PromptError(ValueError):
    """A prompt file that doesn't follow the format."""


@dataclass(frozen=True)
class Prompt:
    task: str
    version: int
    system: str
    user: str
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def version_label(self) -> str:
        return f"v{self.version}"

    @property
    def temperature(self) -> float:
        return float(self.meta.get("temperature", 0))

    @property
    def max_tokens(self) -> int | None:
        value = self.meta.get("max_tokens")
        return None if value is None else int(value)

    def messages(
        self, variables: dict[str, str], previous_error: str | None = None
    ) -> list[dict[str, str]]:
        """The chat messages, with the last try's error appended when retrying."""
        user = Template(self.user).substitute(variables)
        if previous_error:
            user += Template(RETRY_NOTE).substitute(error=previous_error)
        return [
            {"role": "system", "content": Template(self.system).substitute(variables)},
            {"role": "user", "content": user},
        ]


def versions(task: str, root: Path = PROMPTS_DIR) -> list[int]:
    folder = root / task
    if not folder.is_dir():
        return []
    return sorted(int(m.group(1)) for p in folder.iterdir() if (m := _FILE.match(p.name)))


def parse(text: str, task: str, version: int) -> Prompt:
    if not text.startswith("---\n"):
        raise PromptError(f"{task} v{version}: missing front matter")
    try:
        _, front, body = text.split("---\n", 2)
    except ValueError as exc:
        raise PromptError(f"{task} v{version}: front matter isn't closed") from exc
    meta = yaml.safe_load(front) or {}
    if meta.get("task") != task or meta.get("version") != version:
        said = f"{meta.get('task')} v{meta.get('version')}"
        raise PromptError(f"{task} v{version}: its front matter says {said}")
    parts = _SECTION.split(body)
    sections = dict(zip(parts[1::2], (p.strip() for p in parts[2::2]), strict=True))
    if set(sections) != {"system", "user"}:
        raise PromptError(f"{task} v{version}: needs exactly a ## system and a ## user section")
    return Prompt(task, version, sections["system"], sections["user"], meta)


def load(task: str, version: int | None = None, root: Path = PROMPTS_DIR) -> Prompt:
    """A task's prompt: the given version, or the newest."""
    available = versions(task, root)
    if not available:
        raise PromptError(f"No prompt for {task} in {root}")
    chosen = available[-1] if version is None else version
    if chosen not in available:
        raise PromptError(f"{task} has no v{chosen}")
    path = root / task / f"v{chosen}.md"
    return parse(path.read_text(encoding="utf-8"), task, chosen)
