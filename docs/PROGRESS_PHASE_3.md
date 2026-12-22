# Progress — Phase 3

The status board for **Phase 3** (goal guide and Google Calendar). **Read this first in a new session**, after `CLAUDE.md`.
- Phase 2's working notes (Ollama, writing an LLM task, job handlers, evals, seeding `spark_e2e`, screenshot passes) are in `docs/PROGRESS_PHASE_2.md`, and they all still apply.
- The notes for every phase (shell quirks, running the app, test hygiene) are in `docs/PROGRESS.md`.
- Ticket detail and acceptance criteria live in `docs/PHASE_3_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 3 ticket, in the same branch as the ticket.

**Last updated:** 2026-12-22. P3-01 is merged (#62). **P3-02** (goal services) is done on `p3-02-goals` and waiting for review. Next: **P3-03** fit and progress numbers.

---

## Now

| | |
| --- | --- |
| Current phase | **3**: goal guide and Google Calendar (the Phase 1 and 2 gates passed, D-092) |
| Last ticket merged | **P3-01** Phase 3 schema (#62) |
| In review | **P3-02** `p3-02-goals`, PR #63 |
| In progress | Nothing |
| Next | **P3-03** Fit and progress numbers (briefing below) |
| Blocked tickets | **P3-10 to P3-12** need a Google Cloud OAuth client (owner, ~10 minutes; P3-10 writes the steps). Nothing else is blocked |
| Dev database | Migrated to **`0008_phase3_schema`** (head) |

**Waiting on you:**
1. **The defaults in D-098** still stand unless you change them: a plan as nodes started on the device; targets only on existing metrics; how done hours are counted; the free window; calendar conflict rules.
2. **Before P3-10:** have a Google account ready for a Google Cloud project. P3-10's `docs/SETUP_CALENDAR.md` walks through the OAuth client; nothing to do yet.
3. **Still open from Phase 2** (not blocking): the blind sample in `docs/evals/blind-sample.md`, the eval sets, the DESIGN_REVIEW items from D-071 to D-091, and the import of your own journal.

---

## How we work (Phase 3)

Same rhythm as Phases 1 and 2:
- One branch per ticket (`p3-NN-short-name`) from an up-to-date `main`.
- At the end of a ticket: `just lint` and `just test`, screenshots for UI, tick the plan, a `D-0NN` entry, update this file.
- Push, open the PR, **add its number to this file before CI runs**, and wait for both CI jobs.
- The owner merges and replies "Merged. Go ahead".
- Ask before installing anything, pulling a model, or adding a dependency outside CLAUDE.md's list.
- Real-model, real-network and **real-Google** checks run against a throwaway database (`spark_e2e`), never the owner's dev data. Google checks use a test calendar, never the owner's main one, until P3-14.

---

## Tickets

| # | Ticket | Status | PR |
| --- | --- | --- | --- |
| P3-01 | Phase 3 schema: task times, calendar tables, goal metadata | Done (D-099) | #62 |
| P3-02 | Goal services: plan shape, start, pause, finish, versions | In review (D-100) | #63 |
| P3-03 | Fit and progress numbers | Next | |
| P3-04 | The goal conversation (`goal_clarify`) | | |
| P3-05 | Plan generation, auto-trim and Trim it (`plan_goal`) | | |
| P3-06 | Goal guide: the conversation screen | | |
| P3-07 | The plan screen and Start this plan | | |
| P3-08 | Goals list and goal page | | |
| P3-09 | Weekly adjust | | |
| P3-10 | Google Calendar: connect (OAuth) and pick calendars | | |
| P3-11 | Calendar read: events on Today, busy hours | | |
| P3-12 | Calendar write: timed tasks to the Spark calendar and back | | |
| P3-13 | Model evals for the goal tasks | | |
| P3-14 | Phone pass, screenshot pass, audit | | |

---

## Follow-ups and known risks (Phase 3)

1. **Composed screens to review** (no design): the goals list's ⋯ menu, the goal page, calendar events in Today's path, a task's time field, and the calendar in Settings. Each ticket adds its screenshots to `docs/DESIGN_REVIEW.md`.
2. **Plan size on a CPU:** a full plan (milestones, targets, actions) is the longest structured output so far. With the auto-trim retry (D-095), the wait may reach 2–3 minutes. P3-05 measures it; if it's too slow, split milestones from weekly targets into two jobs.
3. **Calendar is the first outward write:** a bug could duplicate or delete events in a real calendar. P3-12 tests against a throwaway Google calendar first, and every outgoing event carries `spark_task_id` so a rerun finds it instead of adding another.
4. **Time zones:** goal weeks, Sundays and calendar days use the laptop's time zone, as Today's note does (D-089).

---

## Next-session briefing: P3-03

**Before:** `just db`. Branch `p3-03-fit` from `main` once P3-02 is merged.

**What to build** (PHASE_3_PLAN P3-03):
- `backend/app/stats/goals.py` (SQL) and a device copy `frontend/src/lib/goalStats.ts` (from Dexie, so the plan screen works offline), checked against shared cases the way `goals.cases.json` is:
  - a plan's planned hours a week;
  - its goal's own hours (`weekly_minutes`);
  - all active goals' total against the week total (D-094);
  - done hours for a week (D-098 #3);
  - "Week 2 of 13 · 3 of 5 this week";
  - `GET /api/goals/{id}/fit`.
- Free hours: the typed week total (a new server setting with its Settings field, or a device setting? Decide and record; D-094 says editable in Settings). The calendar part reads `calendar_events`, which stays empty until P3-11.

**Where P3-02 left things (D-100):**
- Plans are read with `loadPlan(goalId)` on the device (`lib/goals.ts`); only the current `plan_version`'s live targets count (`currentTargets`).
- A target's `est_minutes` is a week for `action` and `metric`, and in all for `once` (count a one-off in the week of its task's `due_date`).
- A recurring task's occurrences come from `lib/recurrence.ts` (the device) and `services/tasks.occurs_on` (the laptop); a done occurrence is a `task_done` event with `payload.occurrence_date`.
- Logged durations are `metric_log` events (`value_num` in seconds); proposed quick-log mappings (`payload.status = "proposed"`) don't count.
- A paused week counts only the days before `paused_at` (the plan's acceptance case: "a week with a goal paused midway").

---

## Working notes for Phase 3

- **Pulled-only tables (P3-01):** a table only the laptop writes gets `device_writes=False` in `TABLES` (`app/services/sync.py`) and goes in `PULL_TABLES` on the device (`src/lib/db.ts`), never in `SYNC_TABLES`. Add it to the test `TRUNCATE` in `tests/conftest.py` too, or its rows leak into other tests' pulls (P3-01 did that once).
- **A Dexie store version** needs an upgrade test in `src/lib/sync.test.ts` and the newest-version assertion bumped.
- **Goal plan logic changes in two places** (`services/goals.py`, `lib/goals.ts`). Change the Python first, run `uv run python scripts/goal_cases.py` from `backend/`, read the diff of `goals.cases.json`, then make the TypeScript match. `test_the_cases_file_is_up_to_date` fails until the file is regenerated.
- **Testing sync with a fake device clock:** keep its times in the past (sync clamps anything more than 24 h ahead), and stamp edits later than the row's `updated_at`, as `nextTimestamp` does; otherwise last-write-wins quietly keeps the older row (`tests/test_goals.py`, `Device`).

---

## Decisions in Phase 3

Details in `docs/DECISIONS.md`.

| ID | Decision |
| --- | --- |
| D-092 | The Phase 1 and Phase 2 gates passed |
| D-093 | Weekly adjust lives on the goal page in Phase 3 |
| D-094 | Hours: per goal, plus a week total across goals |
| D-095 | Fit check: trim once automatically, then offer [Trim it] |
| D-096 | Later weeks run on recurring work; adjust proposes the next week's one-offs |
| D-097 | Google Calendar syncs both ways, in Phase 3 |
| D-098 | Phase 3 defaults (proposed) |
| D-099 | The Phase 3 schema as built (P3-01) |
| D-100 | Goal plans as built (P3-02) |
