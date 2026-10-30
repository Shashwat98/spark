"""The LLM tasks' evals (P2-24, D-090): each builds its prompt with the handler's helpers,
checks the answer with the handler's validators, and adds the properties a good answer has.

Sets live in `sets/<task>.json`. Link judge, chat with notes, radar judge and chunk
summaries were frozen from a throwaway database (`scripts/eval.py freeze`); the rest were
drafted by hand. `llm_check` is a health check, and `summary_reduce` follows
`chunk_summary`'s model (the same summaries, one step up), so neither has its own set.
"""

import json
import math
import re
import uuid
from typing import Any

from pydantic import BaseModel, ValidationError

from app.models import Metric, Tracker
from app.services import companion, quick_logs, radar, sketch, suggestions
from app.services.distill import Neighbour
from app.worker.handlers import InvalidOutput
from app.worker.tasks.chat_notes import ChatAnswer
from app.worker.tasks.companion_note import CompanionNote
from app.worker.tasks.distill_journal import ENTRY_CHARS, checked_against, items_text
from app.worker.tasks.link_suggest import LinkJudgement
from app.worker.tasks.link_suggest import match as match_links
from app.worker.tasks.link_suggest import numbered as numbered_candidates
from app.worker.tasks.map_quick_log import TEXT_CHARS
from app.worker.tasks.map_quick_log import checked_against as quick_log_checked
from app.worker.tasks.radar_match import RadarJudgement, form_lines
from app.worker.tasks.radar_match import match as match_papers
from app.worker.tasks.radar_match import numbered as numbered_papers
from app.worker.tasks.research_form import ResearchForm
from app.worker.tasks.summarise_node import Summary
from app.worker.tasks.think_question import ThinkQuestion, latest, turns_text
from tests.evals.harness import CORPUS_DIR, Case, Task, load_set

ANY_ID = uuid.UUID(int=0)
_WORD = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)*")
_COMMON = frozenset(
    "a about after again all also an and any are as at be been but by can could did do does "
    "for from had has have how i if in into is it its just me more my no not of on or our out "
    "so some than that the their them then there these they this to too up us was we were "
    "what when where which while who why will with would you your".split()
)


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace("’", "'"))


def content_words(text: str) -> set[str]:
    return {w for w in words(text) if w not in _COMMON and len(w) > 2}


def mentions(text: str, phrase: str) -> bool:
    """`phrase` appears in `text` as whole words, ignoring case (a prefix of the last word
    counts: "erosion" for "erode" needs its own entry, but "thrusters" matches "thruster")."""
    pattern = r"\b" + r"\s+".join(re.escape(w) for w in phrase.lower().split())
    return re.search(pattern, text.lower().replace("’", "'")) is not None


def validation_message(exc: ValidationError) -> str:
    return "; ".join(str(e["msg"]).removeprefix("Value error, ") for e in exc.errors())


# ---------------------------------------------------------------- frozen from the database


class LinkJudge(Task):
    name = "link_judge"
    about = (
        "Candidates labelled by topic group. The production thresholds pick the suggestions; "
        "they must all be in-group, and one must be found when an in-group candidate exists."
    )

    def candidates(self, case: Case) -> list[suggestions.Candidate]:
        return [
            suggestions.Candidate(
                ANY_ID, c["type"], c["title"], False, c["similarity"], c["snippet"]
            )
            for c in case["candidates"]
        ]

    def variables(self, case: Case) -> dict[str, str]:
        subject = case["subject"]
        return {
            "type": subject["type"],
            "title": subject["title"],
            "text": subject["text"],
            "candidates": numbered_candidates(self.candidates(case)),
        }

    def output_model(self, case: Case) -> type[BaseModel]:
        return LinkJudgement

    def check(self, case: Case, raw: str) -> Any:
        output = super().check(case, raw)
        match_links(LinkJudgement.model_validate(output), self.candidates(case))  # once each
        return output

    def suggested(self, case: Case, output: Any) -> list[int]:
        """The candidates (0-based) production would suggest from these verdicts."""
        subject_type = case["subject"]["type"]
        scored = []
        for v in output["verdicts"]:
            c = case["candidates"][v["n"] - 1]
            if v["related"]:
                value = suggestions.score(c["similarity"], v["strength"], (subject_type, c["type"]))
                if value >= suggestions.MIN_SCORE:
                    scored.append((value, v["n"] - 1))
        return [n for _, n in sorted(scored, reverse=True)[: suggestions.MAX_SUGGESTIONS]]

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        labels = [c["related"] for c in case["candidates"]]
        picked = self.suggested(case, output)
        agree = sum(v["related"] == labels[v["n"] - 1] for v in output["verdicts"])
        return (
            {
                "suggestions_right": all(labels[n] for n in picked),
                "found_one": bool(picked) or not any(labels),
            },
            {"agreement": agree / len(labels)},
        )

    def show(self, output: Any) -> str:
        return "; ".join(
            f"{v['n']} {'✓' if v['related'] else '✗'} {v['strength']}: {v['reason']}"
            for v in sorted(output["verdicts"], key=lambda v: v["n"])
        )


class RadarJudge(Task):
    name = "radar_judge"
    about = (
        "Real arXiv papers for each idea, labelled related or not by hand. The radar's pick "
        "(one per idea, production thresholds) must be related; one must be found if any is."
    )

    def found(self, case: Case) -> list[radar.Candidate]:
        return [
            radar.Candidate(ANY_ID, p["title"], p.get("year"), p["abstract"], p["similarity"])
            for p in case["papers"]
        ]

    def variables(self, case: Case) -> dict[str, str]:
        return {
            "title": case["title"],
            "idea": case["idea"],
            "form": form_lines(case["form"]),
            "papers": numbered_papers(self.found(case)),
        }

    def output_model(self, case: Case) -> type[BaseModel]:
        return RadarJudgement

    def check(self, case: Case, raw: str) -> Any:
        output = super().check(case, raw)
        match_papers(RadarJudgement.model_validate(output), self.found(case))
        return output

    def picked(self, case: Case, output: Any) -> int | None:
        best: tuple[float, int] | None = None
        for v in output["verdicts"]:
            if not v["related"]:
                continue
            similarity = case["papers"][v["n"] - 1]["similarity"]
            value = suggestions.score(similarity, v["strength"], ("idea", "source"))
            if value >= suggestions.MIN_SCORE and (best is None or value > best[0]):
                best = (value, v["n"] - 1)
        return None if best is None else best[1]

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        labels = [bool(p["related"]) for p in case["papers"]]
        pick = self.picked(case, output)
        agree = sum(v["related"] == labels[v["n"] - 1] for v in output["verdicts"])
        return (
            {
                "no_wrong_match": pick is None or labels[pick],
                "found_one": pick is not None or not any(labels),
            },
            {"agreement": agree / len(labels)},
        )

    def show(self, output: Any) -> str:
        return LinkJudge().show(output)


DECLINING = ("don't say", "do not say", "don't state", "do not state", "does not state")


def same_title(title: str, expected: str) -> bool:
    return title.casefold().removesuffix(" - wikipedia").strip() == expected.casefold()


class ChatNotes(Task):
    name = "chat_notes"
    stream = True
    about = (
        "Questions with the passages retrieval found (frozen). Right: cites a passage from an "
        "expected note, or says the notes don't say when none was retrieved or none fits."
    )

    def variables(self, case: Case) -> dict[str, str]:
        return {"question": case["q"], "passages": case["passages"]}

    def check(self, case: Case, raw: str) -> Any:
        try:
            answer = ChatAnswer(answer=raw, passages=len(case["titles"]))
        except ValidationError as exc:
            raise InvalidOutput(validation_message(exc) + f". The answer was: {raw[:300]}") from exc
        return answer.model_dump(mode="json")

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        titles: list[str] = case["titles"]
        expected: list[str] = case["expect"]
        answerable = any(same_title(t, e) for t in titles for e in expected)
        said = output["answer"].replace("’", "'").lower()
        declined = output["not_in_notes"] or any(d in said for d in DECLINING)
        if answerable:
            cited = [titles[n - 1] for n in output["cited"]]
            right = not declined and any(same_title(t, e) for t in cited for e in expected)
        else:
            right = declined
        return {"right": right}, {}

    def show(self, output: Any) -> str:
        return str(output["answer"])


class ChunkSummary(Task):
    name = "chunk_summary"
    about = (
        "Passages from the corpus (frozen chunks). At most three sentences (validated), much "
        "shorter than the passage, on its topic, and never about 'the passage' itself."
    )

    def variables(self, case: Case) -> dict[str, str]:
        return {"title": case["title"], "section": case["section"], "text": case["text"]}

    def output_model(self, case: Case) -> type[BaseModel]:
        return Summary

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        summary: str = output["summary"]
        shared = content_words(summary) & content_words(case["text"])
        meta = re.search(r"\b(the|this) (passage|author|text|section|excerpt)\b", summary, re.I)
        ratio = len(summary) / max(len(case["text"]), 1)
        return (
            {"shorter": ratio <= 0.6, "on_topic": len(shared) >= 3, "no_meta": meta is None},
            {"length_ratio": ratio},
        )

    def show(self, output: Any) -> str:
        return str(output["summary"])


# ---------------------------------------------------------------- drafted by hand


class ResearchFormTask(Task):
    name = "research_form"
    about = (
        "Casual ideas with terms a good form uses (matched as words in the terms, core "
        "question or queries). Keep: at least half of them used. arXiv checks stay in "
        "`scripts/research_form_eval.py`."
    )

    def cases(self) -> list[Case]:
        """The research-form corpus is the set (`scripts/research_form_eval.py` seeds it too)."""
        spec = json.loads((CORPUS_DIR / "research_form.json").read_text(encoding="utf-8"))
        return [{"id": f"r{n:02d}"} | idea for n, idea in enumerate(spec["ideas"], 1)]

    def variables(self, case: Case) -> dict[str, str]:
        body: str = case["body"]
        return {"title": body.split("\n")[0].strip(), "text": body}

    def output_model(self, case: Case) -> type[BaseModel]:
        return ResearchForm

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        text = " | ".join([output["core_question"], *output["terms"], *output["queries"]])
        expect: list[str] = case["expect"]
        hits = [e for e in expect if mentions(text, e)]
        return (
            {"uses_terms": len(hits) >= math.ceil(len(expect) / 2)},
            {"terms_used": len(hits) / len(expect)},
        )

    def show(self, output: Any) -> str:
        return (
            f"{output['core_question']} · terms: {', '.join(output['terms'])} · "
            f"queries: {' / '.join(output['queries'])}"
        )


def choices_of(case: Case) -> list[quick_logs.Choice]:
    out = []
    for m in case["metrics"]:
        tracker = Tracker(name=m["tracker"])
        options = {"choices": m["choices"]} if m.get("choices") else None
        metric = Metric(
            name=m.get("name", m["tracker"]), type=m["type"], unit=m.get("unit"), options=options
        )
        out.append(quick_logs.Choice(metric, tracker))
    return out


def label(choice: quick_logs.Choice) -> str:
    return quick_logs.describe(choice).split(" [")[0]


def same_value(kind: str, got: Any, want: Any) -> bool:
    if kind in ("number", "duration"):
        if isinstance(got, bool) or not isinstance(got, int | float):
            return False
        return math.isclose(float(got), float(want), rel_tol=0.05, abs_tol=0.01)
    if kind in ("boolean", "scale"):
        return bool(got == want) and type(got) is type(want)
    if kind == "choice":
        return str(got).casefold() == str(want).casefold()
    return bool(content_words(str(got)) & content_words(str(want)))  # text: the gist


class MapQuickLog(Task):
    name = "map_quick_log"
    about = (
        "Quick logs with the person's metrics and the values a careful reader would take. "
        "Keep: exactly the expected metrics, each with the right value (±5%; text by gist)."
    )

    def cases(self) -> list[Case]:
        data = load_set(self.name)
        return [{"metrics": data["profiles"][c.pop("profile")]} | c for c in data["cases"]]

    def variables(self, case: Case) -> dict[str, str]:
        metrics = "\n".join(
            f"{n}. {quick_logs.describe(c)}" for n, c in enumerate(choices_of(case), 1)
        )
        return {"metrics": metrics, "text": case["text"].strip()[:TEXT_CHARS]}

    def output_model(self, case: Case) -> type[BaseModel]:
        return quick_log_checked(choices_of(case))

    def check(self, case: Case, raw: str) -> Any:
        output = super().check(case, raw)
        choices = choices_of(case)
        return {
            "logs": [
                {"metric": label(choices[log["metric"] - 1]), "value": log["value"]}
                for log in output["logs"]
            ]
        }

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        kinds = {label(c): c.metric.type for c in choices_of(case)}
        got = {log["metric"]: log["value"] for log in output["logs"]}
        want = {e["metric"]: e["value"] for e in case["expect"]}
        return (
            {
                "right_metrics": set(got) == set(want),
                "right_values": all(
                    k in got and same_value(kinds[k], got[k], v) for k, v in want.items()
                ),
            },
            {},
        )

    def show(self, output: Any) -> str:
        return ", ".join(f"{log['metric']} = {log['value']}" for log in output["logs"]) or "(none)"


TYPE_NAMES = frozenset(
    "duration number scale boolean yes/no choice text count rating amount value".split()
)


class SketchTrackers(Task):
    name = "sketch_trackers"
    blind = True
    about = (
        "Sentences describing what someone wants to track, with the trackers they imply. "
        "Keep: every expected tracker present with its cadence (and days) and metric types, "
        "no metric named after its type, no more than one tracker beyond those expected, "
        "and existing areas reused."
    )

    def variables(self, case: Case) -> dict[str, str]:
        return {"text": case["text"], "areas": ", ".join(case.get("areas", [])) or "none yet"}

    def output_model(self, case: Case) -> type[BaseModel]:
        return sketch.Drafted

    @staticmethod
    def find(trackers: list[dict[str, Any]], like: list[str]) -> dict[str, Any] | None:
        for t in trackers:
            names = " ".join([t["name"], *(m["name"] for m in t["metrics"])])
            if any(mentions(names, word) for word in like):
                return t
        return None

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        trackers = [t for a in output["areas"] for t in a["trackers"]]
        expected: list[dict[str, Any]] = case["expect"]
        found = [(e, self.find(trackers, e["like"])) for e in expected]
        cadence_right = all(
            t is None
            or (
                t["cadence"] in ([e["cadence"]] if isinstance(e["cadence"], str) else e["cadence"])
                and sorted(t["days"]) == sorted(e.get("days", t["days"]))
            )
            for e, t in found
        )
        types_right = all(
            t is None or set(e.get("types", [])) <= {m["type"] for m in t["metrics"]}
            for e, t in found
        )
        existing = {a.casefold() for a in case.get("areas", [])}
        used = {a["name"].casefold() for a in output["areas"]}
        return (
            {
                "covers": all(t is not None for _, t in found),
                "cadence_right": cadence_right,
                "types_right": types_right,
                "no_type_names": not any(
                    m["name"].casefold() in TYPE_NAMES for t in trackers for m in t["metrics"]
                ),
                "not_too_many": len(trackers) <= len(expected) + 1,
                "reuses_areas": not case.get("reuse") or bool(existing & used),
            },
            {},
        )

    def show(self, output: Any) -> str:
        def metric(m: dict[str, Any]) -> str:
            extra = m.get("unit") or ", ".join(m.get("choices") or []) or ""
            return f"{m['name']} {m['type']}{f' ({extra})' if extra else ''}"

        def cadence(t: dict[str, Any]) -> str:
            return str(t["cadence"]) + (f" {t['days']}" if t["days"] else "")

        return " | ".join(
            f"{a['name']}: "
            + "; ".join(
                f"{t['name']} ({cadence(t)}: {', '.join(metric(m) for m in t['metrics'])})"
                for t in a["trackers"]
            )
            for a in output["areas"]
        )


_CLOSED = re.compile(
    r"^(do|does|did|is|are|was|were|have|has|had|can|could|will|would|should|shall|am)\b", re.I
)
_ADVICE = re.compile(
    r"\b(you should|try|consider|might want|it might help|make sure|have you tried|"
    r"you could|why not|remember to)\b",
    re.I,
)
_PRAISE = re.compile(
    r"\b(great|amazing|wonderful|proud|impressive|well done|good job|brave|awesome|"
    r"that's okay|it's okay|don't worry)\b",
    re.I,
)


class ThinkQuestionTask(Task):
    name = "think_question"
    stream = True
    blind = True
    about = (
        "Journal entries, some mid-session. Keep: one open question (not yes/no), no advice "
        "or praise, at most 25 words, and not a repeat of a question already asked."
    )

    def variables(self, case: Case) -> dict[str, str]:
        return {
            "entry": latest(case["entry"]) or "(nothing yet)",
            "turns": turns_text(case.get("turns", [])),
        }

    def check(self, case: Case, raw: str) -> Any:
        try:
            return ThinkQuestion(question=raw).model_dump(mode="json")
        except ValidationError as exc:
            raise InvalidOutput(validation_message(exc) + f". You wrote: {raw[:200]}") from exc

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        question: str = output["question"]
        asked = [t["question"] for t in case.get("turns", [])]

        def overlap(a: str, b: str) -> float:
            x, y = content_words(a), content_words(b)
            return len(x & y) / max(len(x | y), 1)

        return (
            {
                "open": _CLOSED.match(question) is None,
                "no_advice": _ADVICE.search(question) is None,
                "no_praise": _PRAISE.search(question) is None,
                "short": len(question.split()) <= 25,
                "new": all(overlap(question, q) < 0.6 for q in asked),
            },
            {},
        )

    def show(self, output: Any) -> str:
        return str(output["question"])


def copied(body: str, entry: str, run: int = 8) -> bool:
    """`body` repeats `run` or more words of `entry` in a row."""
    source = words(entry)
    grams = {tuple(source[i : i + run]) for i in range(len(source) - run + 1)}
    said = words(body)
    return any(tuple(said[i : i + run]) in grams for i in range(len(said) - run + 1))


class DistillJournal(Task):
    name = "distill_journal"
    blind = True
    about = (
        "Journal entries with the brain items retrieval would offer. Keep: a sensible number "
        "of proposals (an ordinary day may give none), none copying 8+ words of the entry, "
        "none already proposed, links only to items that fit, and the expected topics covered."
    )

    def cases(self) -> list[Case]:
        data = load_set(self.name)
        return [c | {"items": [data["items"][k] for k in c["items"]]} for c in data["cases"]]

    def neighbours(self, case: Case) -> list[Neighbour]:
        return [Neighbour(ANY_ID, i["type"], i["title"], i["snippet"]) for i in case["items"]]

    def variables(self, case: Case) -> dict[str, str]:
        return {
            "entry": latest(case["entry"], ENTRY_CHARS),
            "items": items_text(self.neighbours(case)),
            "already": "\n".join(f"- {t}" for t in case.get("already", [])) or "Nothing yet.",
        }

    def output_model(self, case: Case) -> type[BaseModel]:
        return checked_against(len(case["items"]))

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        expect = case["expect"]
        proposals: list[dict[str, Any]] = output["proposals"]
        already = [t.casefold() for t in case.get("already", [])]
        text = " | ".join(f"{p['title']} {p['body']}" for p in proposals)
        return (
            {
                "count_ok": expect["min"] <= len(proposals) <= expect["max"],
                "no_copy": not any(copied(p["body"], case["entry"]) for p in proposals),
                "not_repeated": not any(p["title"].casefold() in already for p in proposals),
                "links_fit": all(
                    n in expect.get("relevant", []) for p in proposals for n in p["links"]
                ),
                "covers": all(
                    any(mentions(text, w) for w in topic) for topic in expect.get("topics", [])
                ),
            },
            {},
        )

    def show(self, output: Any) -> str:
        return (
            " | ".join(
                f"{p['type']}: {p['title']} — {p['body']}"
                + (f" → {p['links']}" if p["links"] else "")
                for p in output["proposals"]
            )
            or "(nothing proposed)"
        )


_NUMBER = re.compile(r"\d+(?:[.,]\d+)?|½")


def today_numbers(facts: dict[str, Any]) -> set[float]:
    today = {
        "today": [t["today"] for t in facts.get("logged_this_week", []) if t.get("today")],
        "tasks": facts.get("tasks_done_today", {}),
    }
    return companion.allowed_numbers(today)


def said_numbers(note: str) -> list[float]:
    found = [0.5 if m == "½" else float(m.replace(",", ".")) for m in _NUMBER.findall(note)]
    return found + companion.word_numbers(note)


class CompanionNoteTask(Task):
    name = "companion_note"
    stream = True
    blind = True
    about = (
        "Days of facts, as `companion.facts` computes them. Valid: passes the production "
        "guard (no guilt words, only the facts' numbers). Keep: a number said without "
        "'yesterday' or 'week' belongs to today, and the note names something from the facts."
    )

    def variables(self, case: Case) -> dict[str, str]:
        return {"facts": companion.facts_text(case["facts"])}

    def check(self, case: Case, raw: str) -> Any:
        try:
            note = CompanionNote(text=raw).text
            return {"text": companion.check_note(note, companion.allowed_numbers(case["facts"]))}
        except (ValueError, ValidationError) as exc:
            raise InvalidOutput(f"{exc}. You wrote: {raw[:200]}") from exc

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        note: str = output["text"]
        facts = case["facts"]
        elsewhere = re.search(r"\b(yesterday|week|days)\b", note, re.I) is not None
        stray = [n for n in said_numbers(note) if n not in today_numbers(facts) | {0.0, 1.0}]
        names = [t["tracker"] for t in facts.get("logged_this_week", [])]
        names += [k for t in facts.get("logged_this_week", []) for k in t.get("today", {})]
        names += facts.get("tasks_done_today", {}).get("titles", [])
        names += ["journal", "notes", "ideas", "idea", "note", "tasks", "task"]
        named = any(mentions(note, w) for n in names for w in content_words(n))
        return {"right_day": elsewhere or not stray, "names_something": named}, {}

    def show(self, output: Any) -> str:
        return str(output["text"])


TASKS: dict[str, Task] = {
    t.name: t
    for t in (
        LinkJudge(),
        ChatNotes(),
        ResearchFormTask(),
        RadarJudge(),
        ChunkSummary(),
        MapQuickLog(),
        SketchTrackers(),
        ThinkQuestionTask(),
        DistillJournal(),
        CompanionNoteTask(),
    )
}
