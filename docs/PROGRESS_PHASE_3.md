# Progress — Phase 3

The status board for **Phase 3** (goal guide and Google Calendar). **Read this first in a new session**, after `CLAUDE.md`.
- Phase 2's working notes (Ollama, writing an LLM task, job handlers, evals, seeding `spark_e2e`, screenshot passes) are in `docs/PROGRESS_PHASE_2.md`, and they all still apply.
- The notes for every phase (shell quirks, running the app, test hygiene) are in `docs/PROGRESS.md`.
- Ticket detail and acceptance criteria live in `docs/PHASE_3_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 3 ticket, in the same branch as the ticket.

**Last updated:** 2026-12-22. P3-02 is merged (#63). **P3-03** (fit and progress numbers) is done on `p3-03-fit` and waiting for review. Next: **P3-04** the goal conversation.

---

## Now

| | |
| --- | --- |
| Current phase | **3**: goal guide and Google Calendar (the Phase 1 and 2 gates passed, D-092) |
| Last ticket merged | **P3-02** Goal services (#63) |
| In review | **P3-03** `p3-03-fit`, PR #PRNUM |
| In progress | Nothing |
| Next | **P3-04** The goal conversation (briefing below) |
| Blocked tickets | **P3-10 to P3-12** need a Google Cloud OAuth client (owner, ~10 minutes; P3-10 writes the steps). Nothing else is blocked |
| Dev database | Migrated to **`0008_phase3_schema`** (head) |

**Waiting on you:**
1. **The defaults in D-098** still stand unless you change them: a plan as nodes started on the device; targets only on existing metrics; how done hours are counted; the free window; calendar conflict rules.
2. **P3-03's choices (D-101)**, if you'd like any different: the week total is a server setting, set in **Settings → Goals** (composed; screenshots in `artifacts/screens/p3-03/`, flagged in DESIGN_REVIEW). The day a goal is paused or finished still counts in that week. A daily metric target counts each day as one of the "3 of 5". Limits (`at_most` targets) carry no hours.
3. **Before P3-10:** have a Google account ready for a Google Cloud project. P3-10's `docs/SETUP_CALENDAR.md` walks through the OAuth client; nothing to do yet.
4. **Still open from Phase 2** (not blocking): the blind sample in `docs/evals/blind-sample.md`, the eval sets, the DESIGN_REVIEW items from D-071 to D-091, and the import of your own journal.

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
| P3-02 | Goal services: plan shape, start, pause, finish, versions | Done (D-100) | #63 |
| P3-03 | Fit and progress numbers | In review (D-101) | #PRNUM |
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
4. **Time zones:** goal weeks, Sundays and calendar days use the laptop's time zone, as Today's note does (D-089). On the phone, `goalStats.ts` uses the device's own days, as Today does.
5. **A goal mid-conversation (for P3-04):** the plan keeps the conversation on the draft goal node (`metadata.clarify`), but `GoalMeta` requires `outcome`, `weeks` and `weekly_minutes`, and sync checks plan-node metadata whole (D-100). P3-04 must choose: allow a draft goal (those fields optional until it's complete), or keep the turns on the laptop until it's done. See the briefing.
6. **Goal numbers use the current plan version only (D-101):** after an adjust, an earlier week is counted with the new targets, and a resumed goal counts its paused days again. That's fine for "this week" and Weekly adjust's last week (read before the adjust is written). If history views ever need old weeks exactly, they'll need the version per week.
7. **Free hours with the calendar (P3-11):** the free window setting and "window − busy − other goals" are still to build. `fit` already returns `busy_minutes` (timed busy events in the week), and there's a `TODO(phase-3)` in both `stats/goals.py` and `goalStats.ts`.

---

## Next-session briefing: P3-04

**Before:** `just db`, and Ollama running for the real-model check. Branch `p3-04-clarify` from `main` once P3-03 is merged.

**What to build** (PHASE_3_PLAN P3-04):
- `prompts/goal_clarify/v1.md`: one companion question per turn, toward outcome, timeframe, reason and weekly hours.
  - The weekly-hours question always offers 3–5 h / 6–8 h / 10 or more.
  - At most 6 questions; then the remaining fields get defaults, marked `assumed` (`GoalMeta.assumed`).
  - A Pydantic-validated output: a question or done, the quick replies, and the fields known so far.
- A `goal_clarify` job per turn at priority 10, streaming into the job row like Think with me (D-085): `api/journal.py` (`POST /journal/think` and its poll) and `worker/tasks/think_question.py`. Register the kind in `worker/tasks/__init__.py`; ARCHITECTURE names `POST /goals/clarify`, which goes in `api/goals.py` (P3-03 made it).
- The prompt sees the person's areas, active goals with their hours, and the week's load as numbers (P3-03):
  - `stats.plan_minutes` per goal;
  - `settings.goal_week_minutes`: when it's null, the conversation asks "hours a week for all goals" once (D-094), saved with `PATCH /api/settings {goal_week_minutes}`;
  - `stats.busy_minutes` (0 until P3-11).
- Real-model check on `spark_e2e` with 5 goals of different kinds; results in `docs/evals/goal_clarify-results.md`.

**Decide first (follow-up 5):** where a half-finished conversation lives. The plan says the draft goal node's `metadata.clarify`, so leaving and coming back resumes it. But a goal node's metadata must pass `GoalMeta` (outcome, weeks, weekly_minutes required), on the laptop and in sync. The simplest fit is probably a draft goal whose fields are optional until the conversation is done and that can't start. That changes D-099/D-100's models, so record it, and ask if it isn't clear-cut.

**Done when:** each of the 5 goals reaches a complete goal in ≤ 6 questions, and the conversation never asks for something it was already told.

---

## Working notes for Phase 3

- **Pulled-only tables (P3-01):** a table only the laptop writes gets `device_writes=False` in `TABLES` (`app/services/sync.py`) and goes in `PULL_TABLES` on the device (`src/lib/db.ts`), never in `SYNC_TABLES`. Add it to the test `TRUNCATE` in `tests/conftest.py` too, or its rows leak into other tests' pulls (P3-01 did that once).
- **A Dexie store version** needs an upgrade test in `src/lib/sync.test.ts` and the newest-version assertion bumped.
- **Goal plan logic changes in two places** (`services/goals.py`, `lib/goals.ts`). Change the Python first, run `uv run python scripts/goal_cases.py` from `backend/`, read the diff of `goals.cases.json`, then make the TypeScript match. `test_the_cases_file_is_up_to_date` fails until the file is regenerated.
- **Goal numbers change in two places too (P3-03):** `app/stats/goals.py` and `lib/goalStats.ts`, checked against `goalStats.cases.json`. Its numbers are written by hand in `scripts/goal_stats_cases.py` (with the sums in comments), because the SQL side needs a database. Change the Python first and regenerate the file (`uv run python scripts/goal_stats_cases.py`); both tests then run the cases. Keep the same order of operations on both sides so they round alike (`round_half_up` is `floor(x + 0.5)`, never Python's `round`).
- **The case tests run in UTC:** `test_goal_stats.py` passes `tz=UTC`, and `goalStats.test.ts` sets `process.env.TZ` for its file and puts it back after (Node honours the change at run time; the first test checks it).
- **Loading case rows into Postgres:** `tests/test_goal_stats.py` `load_world` inserts JSON rows table by table, converting strings by each column's Python type. Reuse it for later shared cases.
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
| D-101 | Goal numbers as built (P3-03): the week total is a server setting |
