"""Today's companion note (P2-23, D-089): facts from SQL, a guarded line from the model."""

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_sessionmaker
from app.models import Event, Metric, Node, Task
from app.services import companion
from app.worker import tasks  # noqa: F401 (registers the handlers)
from tests.factories import area, syncable, tracker
from tests.test_search import FakeOllama, ollama, run

__all__ = ["ollama"]  # the fixture

DAY = date(2026, 10, 28)  # a Wednesday; the week began on Monday the 26th


def at(day: date, hour: int = 12) -> datetime:
    return datetime(day.year, day.month, day.day, hour, tzinfo=UTC)


async def seed(session: AsyncSession, day: date) -> None:
    music = area("Music")
    session.add(music)
    await session.flush()
    guitar, mood, journal_t = (
        tracker(music.id, "Guitar"),
        tracker(music.id, "Mood"),
        tracker(music.id, "Diary"),
    )
    session.add_all([guitar, mood, journal_t])
    await session.flush()
    practice = Metric(**syncable(tracker_id=guitar.id, name="Guitar", type="duration"))
    felt = Metric(**syncable(tracker_id=mood.id, name="Mood", type="scale"))
    line = Metric(**syncable(tracker_id=journal_t.id, name="One line", type="text"))
    session.add_all([practice, felt, line])
    await session.flush()

    def log(metric: Metric, when: datetime, **fields: Any) -> Event:
        return Event(
            **syncable(kind="metric_log", metric_id=metric.id, ts=when, payload={}) | fields
        )

    yesterday, monday, last_week = (
        day - timedelta(days=1),
        day - timedelta(days=2),
        day - timedelta(days=7),
    )
    session.add_all(
        [
            log(practice, at(day, 9), value_num=1800),
            log(practice, at(yesterday), value_num=1200),
            log(practice, at(monday), value_num=600),
            log(practice, at(last_week), value_num=3600),  # last week: not counted
            log(felt, at(day, 8), value_num=4),
            log(felt, at(day, 10), value_num=5, payload={"status": "proposed"}),  # not confirmed
            log(felt, at(yesterday), value_num=2, deleted_at=at(yesterday)),  # deleted
            log(line, at(day), value_text="a private sort of line"),  # their own words: left out
        ]
    )
    scales = Task(**syncable(title="Practise scales", status="open"))
    letter = Task(**syncable(title="Send the cover letter", status="open"))
    session.add_all([scales, letter])
    await session.flush()
    session.add_all(
        [
            Event(**syncable(kind="task_done", task_id=letter.id, ts=at(day, 11), payload={})),
            Event(**syncable(kind="task_done", task_id=scales.id, ts=at(yesterday), payload={})),
        ]
    )
    session.add_all(
        [
            Node(
                **syncable(type="idea", title="Magnetic sail", metadata_={}, created_at=at(monday))
            ),
            Node(
                **syncable(
                    type="note", title="Secret", private=True, metadata_={}, created_at=at(monday)
                )
            ),
            Node(
                **syncable(
                    type="journal_entry",
                    title="Night",
                    body="private words",
                    private=True,
                    metadata_={},
                    created_at=at(yesterday),
                )
            ),
        ]
    )
    await session.flush()


async def test_the_facts_are_only_what_happened_and_nothing_private(session: AsyncSession) -> None:
    await seed(session, DAY)

    found = await companion.facts(session, DAY, tz=UTC)

    assert found == {
        "weekday": "Wednesday",
        "logged_this_week": [
            {
                "tracker": "Guitar",
                "days_logged_this_week": 3,
                "today": {"Guitar": "30 min"},
                "yesterday": {"Guitar": "20 min"},
            },
            {"tracker": "Mood", "days_logged_this_week": 1, "today": {"Mood": "4 of 5"}},
            {"tracker": "Diary", "days_logged_this_week": 1},
        ],
        "tasks_done_today": {"count": 1, "titles": ["Send the cover letter"]},
        "tasks_done_yesterday": 1,
        "brain_items_added_this_week": 1,
        "journal_entries_this_week": 1,
    }
    assert companion.facts_text(found) == (
        "It's Wednesday.\n"
        "Today: Guitar 30 min; Mood 4 of 5.\n"
        "Finished today: Send the cover letter.\n"
        "Yesterday: Guitar 20 min.\n"
        "Tasks finished yesterday: 1.\n"
        "Days with something this week, per tracker: Guitar on 3, Mood on 1, Diary on 1.\n"
        "Notes and ideas added this week: 1.\n"
        "Journal entries this week: 1."
    )
    text = str(found)
    assert "private" not in text and "Secret" not in text  # no private text, nothing private
    assert companion.allowed_numbers(found) >= {30.0, 20.0, 3.0, 4.0, 5.0, 1.0}


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("You missed guitar yesterday, but today is new.", "missed"),
        ("Keep the streak going with Guitar.", "streak"),
        ("You should practise more.", "should"),
        ("Guitar on 6 days this week.", "6 isn't one"),
        ("Seven days of Mood, lovely.", "7 isn't one"),
        ("Forty-five minutes of Guitar.", "45 isn't one"),
        ("You logged Mood.", "logged"),
        ("Not yet, but soon.", "yet"),
        ("One run this week so far.", "so far"),
        ("Mood 4 of 5, even if yesterday was lower.", "lower"),
        ("One. Two. Three. Four.", "sentences"),
        ("word " * 50, "characters"),
    ],
)
def test_the_guard_rejects_guilt_and_invented_numbers(line: str, problem: str) -> None:
    with pytest.raises(ValueError, match=problem):
        companion.check_note(line, {30.0, 3.0, 4.0, 5.0})


def test_the_guard_keeps_a_kind_specific_line() -> None:
    line = (
        "  “Thirty minutes of guitar this morning, and three days of it this week. Nice rhythm.” "
    )
    assert companion.check_note(line.replace("Thirty", "30"), {30.0, 3.0}) == (
        "30 minutes of guitar this morning, and three days of it this week. Nice rhythm."
    )


async def seed_today() -> None:
    async with get_sessionmaker()() as session, session.begin():
        await seed(session, date.today())


async def test_the_note_is_written_once_then_kept(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    await seed_today()
    ollama.answers = [
        "You stopped missing guitar.",
        "Half an hour of Guitar today, after 20 min yesterday.",
    ]
    day = date.today().isoformat()

    asked = (await auth_client.post("/api/companion/note", json={"day": day})).json()
    assert asked["status"] == "queued" and asked["text"] is None
    await run("companion_note")
    got = (await auth_client.get(f"/api/companion/note/{asked['job_id']}")).json()

    assert got == {
        "status": "done",
        "text": "Half an hour of Guitar today, after 20 min yesterday.",
        "job_id": asked["job_id"],
    }
    assert "never say “missing”" in ollama.chats[1]["messages"][1]["content"]  # told why, once
    facts_sent = ollama.chats[0]["messages"][1]["content"]
    assert "Send the cover letter" in facts_sent and "private" not in facts_sent

    again = (await auth_client.post("/api/companion/note", json={"day": day})).json()
    assert again == {"status": "done", "text": got["text"], "job_id": None}  # same facts: kept
    async with get_sessionmaker()() as session, session.begin():  # a new log within 2 hours
        task = Task(**syncable(title="Water the plants", status="open"))
        session.add(task)
        await session.flush()
        session.add(
            Event(**syncable(kind="task_done", task_id=task.id, ts=datetime.now(UTC), payload={}))
        )
    still = (await auth_client.post("/api/companion/note", json={"day": day})).json()
    assert still["status"] == "done" and len(ollama.chats) == 2


async def test_a_note_that_fails_twice_leaves_the_canned_line(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    await seed_today()
    ollama.answers = ["Don't break the streak.", "You're behind on Mood."]
    asked = (
        await auth_client.post("/api/companion/note", json={"day": date.today().isoformat()})
    ).json()
    await run("companion_note")
    got = (await auth_client.get(f"/api/companion/note/{asked['job_id']}")).json()
    assert got["status"] == "none" and got["text"] is None
    # Asked again with the same facts: no new attempt for a while.
    again = (
        await auth_client.post("/api/companion/note", json={"day": date.today().isoformat()})
    ).json()
    assert again["status"] == "none" and len(ollama.chats) == 2


async def test_nothing_this_week_means_no_note(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    out = (
        await auth_client.post("/api/companion/note", json={"day": date.today().isoformat()})
    ).json()
    assert out == {"status": "none", "text": None, "job_id": None}
    assert ollama.chats == []
