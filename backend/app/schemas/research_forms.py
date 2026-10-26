"""A research form as a device sends it back (P2-12, D-078). services/research_forms.py
has the rules: only an edit (`written_by: "you"`) is taken, and it becomes the person's."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

Phrase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Query = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]


def distinct(items: list[str]) -> list[str]:
    """Drop repeats (case-insensitively), keeping the first spelling and the order."""
    seen: set[str] = set()
    kept = []
    for item in items:
        if item.casefold() not in seen:
            seen.add(item.casefold())
            kept.append(item)
    return kept


class FormFields(BaseModel):
    """What a research form says. The person's edits may be looser than Spark's output."""

    model_config = ConfigDict(extra="ignore")

    core_question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=400)
    ]
    terms: Annotated[list[Phrase], AfterValidator(distinct), Field(max_length=30)]
    subfields: Annotated[list[Phrase], AfterValidator(distinct), Field(max_length=10)]
    queries: Annotated[list[Query], AfterValidator(distinct), Field(max_length=6)]


class DeviceForm(FormFields):
    """A form as a device sends it back. Only an edit (`written_by: "you"`) counts."""

    written_by: Literal["spark", "you"] = "spark"
