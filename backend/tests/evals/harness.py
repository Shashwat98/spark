"""Model evals per task (P2-24, D-090): one case → the task's real prompt, check and properties.

A case is what the task's handler would put in its prompt, built with the handler's own
helpers, plus what a good answer looks like. `run_case` asks one model the way the worker
does (the same prompt file, schema, temperature and token budget, and one retry with the
error, D-069) and scores the answer: did it validate, how long it took, and which
properties hold. A **keep** is a valid answer with every property true; numbers on a
scale (agreement with labels) are `scores`, averaged in the report.

Nothing here touches a database: retrieval-dependent inputs (link candidates, chat
passages, radar papers) were frozen from a throwaway database by `scripts/eval.py freeze`,
so every model reads exactly the same thing.
"""

import json
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, ClassVar

from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.llm import client, prompts
from app.llm.router import Route
from app.llm.structured import describe
from app.worker.handlers import InvalidOutput

EVALS_DIR = Path(__file__).resolve().parent
SETS_DIR = EVALS_DIR / "sets"
CORPUS_DIR = EVALS_DIR / "corpus"

Case = dict[str, Any]


@dataclass
class Result:
    task: str
    case: str
    model: str
    prompt: str
    valid: bool
    retried: bool
    seconds: float
    output: Any = None
    error: str | None = None
    checks: dict[str, bool] = field(default_factory=dict)
    scores: dict[str, float] = field(default_factory=dict)

    @property
    def keep(self) -> bool:
        return self.valid and all(self.checks.values())

    def as_json(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Result":
        return cls(**data)


class Task(ABC):
    """One LLM task's eval: how a case becomes a prompt, and what a good answer is."""

    name: ClassVar[str]  # the prompt's task, prompts/<name>/
    stream: ClassVar[bool] = False  # a plain-text answer (checked in code), not JSON
    blind: ClassVar[bool] = False  # outputs go into the owner's blind sample
    about: ClassVar[str] = ""  # one line for the report: what's checked

    def cases(self) -> list[Case]:
        cases: list[Case] = load_set(self.name)["cases"]
        return cases

    @abstractmethod
    def variables(self, case: Case) -> dict[str, str]:
        """The prompt's variables, as the handler builds them."""

    def output_model(self, case: Case) -> type[BaseModel]:
        raise NotImplementedError(f"{self.name} streams; it has no output model")

    def check(self, case: Case, raw: str) -> Any:
        """The validated answer as JSON, or InvalidOutput with what the model is told."""
        model = self.output_model(case)
        try:
            return model.model_validate_json(raw).model_dump(mode="json")
        except ValidationError as exc:
            raise InvalidOutput(describe(exc, raw)) from exc

    def check_last(self, case: Case, raw: str) -> Any:
        """The retry's check, for a handler that is easier on its last try."""
        return self.check(case, raw)

    def follow_up(self, case: Case, output: Any) -> Case | None:
        """A second question the handler asks at once after this answer (`plan_goal` asks for
        a lighter plan), as a case; None for most. An answer that doesn't validate is dropped."""
        return None

    def settle(self, first: Any, second: Any) -> Any:
        """Which of the two answers the handler keeps."""
        return second

    @abstractmethod
    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        """Checks (all must hold for a keep) and scores, for a valid answer."""

    def show(self, output: Any) -> str:
        """The answer as the report shows it."""
        return json.dumps(output, ensure_ascii=False)


def load_set(task: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((SETS_DIR / f"{task}.json").read_text(encoding="utf-8"))
    return data


def local_route(task: str, model: str, settings: Settings | None = None) -> Route:
    s = settings or get_settings()
    return Route(task, "local", s.ollama_base_url, "ollama", model, private=True)


async def ask(task: Task, case: Case, route: Route, error: str | None) -> str:
    prompt = prompts.load(task.name)
    messages = prompt.messages(task.variables(case), error)
    if task.stream:
        pieces = [
            piece
            async for piece in client.chat_stream(
                route, messages, temperature=prompt.temperature, max_tokens=prompt.max_tokens
            )
        ]
        return "".join(pieces)
    output = task.output_model(case)
    return await client.chat_json(
        route,
        messages,
        output.model_json_schema(),
        name=output.__name__,
        temperature=prompt.temperature,
        max_tokens=prompt.max_tokens,
    )


async def run_case(task: Task, case: Case, model: str, settings: Settings | None = None) -> Result:
    """One case on one model: the first try, and one retry with the error if it didn't
    validate. Transient and Park (Ollama down, model missing) propagate: the run stops."""
    route = local_route(task.name, model, settings)
    prompt = prompts.load(task.name)
    label = f"{prompt.task} {prompt.version_label}"
    error: str | None = None
    started = time.monotonic()
    for attempt in range(2):
        try:
            raw = await ask(task, case, route, error)
            output = task.check(case, raw) if attempt == 0 else task.check_last(case, raw)
        except InvalidOutput as exc:
            error = str(exc)
            continue
        if (again := task.follow_up(case, output)) is not None:
            try:
                second = task.check(again, await ask(task, again, route, None))
                output = task.settle(output, second)
            except InvalidOutput:
                pass  # the first answer stands, as in the handler
        checks, scores = task.properties(case, output)
        return Result(
            task.name,
            str(case["id"]),
            model,
            label,
            valid=True,
            retried=attempt == 1,
            seconds=round(time.monotonic() - started, 1),
            output=output,
            checks=checks,
            scores=scores,
        )
    return Result(
        task.name,
        str(case["id"]),
        model,
        label,
        valid=False,
        retried=True,
        seconds=round(time.monotonic() - started, 1),
        error=error,
    )
