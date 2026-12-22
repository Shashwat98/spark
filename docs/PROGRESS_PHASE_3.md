# Progress — Phase 3

The status board for **Phase 3** (goal guide and Google Calendar). **Read this first in a new session**, after `CLAUDE.md`.
- Phase 2's working notes (Ollama, writing an LLM task, job handlers, evals, seeding `spark_e2e`, screenshot passes) are in `docs/PROGRESS_PHASE_2.md`, and they all still apply.
- The notes for every phase (shell quirks, running the app, test hygiene) are in `docs/PROGRESS.md`.
- Ticket detail and acceptance criteria live in `docs/PHASE_3_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 3 ticket, in the same branch as the ticket.

**Last updated:** 2026-12-22. P3-04 is merged (#65). **P3-05** (plan generation and trim) is done on `p3-05-plan` and waiting for review. Next: **P3-06**, the conversation screen.

---

## Now

| | |
| --- | --- |
| Current phase | **3**: goal guide and Google Calendar (the Phase 1 and 2 gates passed, D-092) |
| Last ticket merged | **P3-04** The goal conversation (#65) |
| In review | **P3-05** `p3-05-plan`, PR #PRNUM |
| In progress | Nothing |
| Next | **P3-06** Goal guide: the conversation screen (briefing below) |
| Blocked tickets | **P3-10 to P3-12** need a Google Cloud OAuth client (owner, ~10 minutes; P3-10 writes the steps). Nothing else is blocked |
| Dev database | Migrated to **`0008_phase3_schema`** (head) |

**Waiting on you:**
1. **The defaults in D-098** still stand unless you change them: a plan as nodes started on the device; targets only on existing metrics; how done hours are counted; the free window; calendar conflict rules.
2. **P3-03's choices (D-101)**, if you'd like any different: the week total is a server setting, set in **Settings → Goals** (composed; screenshots in `artifacts/screens/p3-03/`, flagged in DESIGN_REVIEW). The day a goal is paused or finished still counts in that week. A daily metric target counts each day as one of the "3 of 5". Limits (`at_most` targets) carry no hours.
3. **P3-04 (D-102):** read `docs/evals/goal_clarify-results.md` (five conversations on the real model). The copy to check: the fixed fallback questions ("By when would you like this to be true?", "How much time could you give this each week?", "And how many hours a week do you have for all your goals together?", "What makes this matter to you?"), the week-total replies "6 h / 10 h / 15 or more", and the defaults when nothing was said: 13 weeks, 4 h a week. The AI queue row names the job "Talking through a goal".
4. **P3-05 (D-103):** read `docs/evals/plan_goal-results.md` (seven plans on the real model). Plans use about a third to three quarters of the hours given, which is on the light side; say if you'd like the prompt to aim closer to your hours. The AI queue names the job "Drafting a plan".
5. **Before P3-10:** have a Google account ready for a Google Cloud project. P3-10's `docs/SETUP_CALENDAR.md` walks through the OAuth client; nothing to do yet.
6. **Still open from Phase 2** (not blocking): the blind sample in `docs/evals/blind-sample.md`, the eval sets, the DESIGN_REVIEW items from D-071 to D-091, and the import of your own journal.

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
| P3-03 | Fit and progress numbers | Done (D-101) | #64 |
| P3-04 | The goal conversation (`goal_clarify`) | Done (D-102) | #65 |
| P3-05 | Plan generation, auto-trim and Trim it (`plan_goal`) | In review (D-103) | #PRNUM |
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
2. **Plan size on a CPU (measured in P3-05, D-103):** a plan takes 30–70 s on gemma4:e4b, and about 2 min when it's trimmed automatically. That's fine for one job. P3-06 shows the inline thinking state while it waits.
3. **Calendar is the first outward write:** a bug could duplicate or delete events in a real calendar. P3-12 tests against a throwaway Google calendar first, and every outgoing event carries `spark_task_id` so a rerun finds it instead of adding another.
4. **Time zones:** goal weeks, Sundays and calendar days use the laptop's time zone, as Today's note does (D-089). On the phone, `goalStats.ts` uses the device's own days, as Today does.
5. **Draft goals (P3-04, D-102):** P3-06 must call `finishDraft` when a turn comes back done, and save the returned week total with `saveGoalWeekMinutes` (it needs the laptop, which the conversation has anyway). P3-08's goals list should show drafts as "Still talking it through" and resume them. A draft abandoned forever just sits there: P3-08 can offer to delete it (a tombstone, with Undo).
6. **Goal numbers use the current plan version only (D-101):** after an adjust, an earlier week is counted with the new targets, and a resumed goal counts its paused days again. That's fine for "this week" and Weekly adjust's last week (read before the adjust is written). If history views ever need old weeks exactly, they'll need the version per week.
7. **Free hours with the calendar (P3-11):** the free window setting and "window − busy − other goals" are still to build. `fit` already returns `busy_minutes` (timed busy events in the week), and there's a `TODO(phase-3)` in both `stats/goals.py` and `goalStats.ts`.
8. **Turn speed:** about 12 s a turn on gemma4:e4b; the first turn after the model loads took up to 70 s. P3-06 shows the question streaming in, so the wait reads as typing.
9. **Plan proposals (P3-05, D-103):**
   - Plans come out light (about a third to three quarters of the hours given).
   - A first-week one-off sometimes repeats a weekly action.
   - Milestones count from the day the plan was proposed, not the day it starts. A plan started weeks later keeps its old dates; P3-07 could shift them on Start.

---

## Next-session briefing: P3-06

**Before:** `just db`, and `just dev` with Ollama for trying the flow. Branch `p3-06-guide` from `main` once P3-05 is merged.

**What to build** (PHASE_3_PLAN P3-06, SCREENS §10.2): the conversation screen, from + New goal to step 4.
- **Layout:** full screen, with no tab bar. The top bar has "Goals" (back) and "Step n of 4 · {name}", with the 4-segment bar under it. Turns are styled like Think with me (§9.3). Quick replies are 44 px chips, with "Or type your answer…". The footer caption is "You can change everything before the plan starts."
- **Step 1, the conversation** (P3-04, `lib/goalClarify.ts`):
  - `startDraftGoal`, then `askNext` and `useClarifyTurn`; the question streams in while `partial`;
  - `answer`, then ask again;
  - when a turn comes back `done`, `finishDraft`, and save the returned week total with `saveGoalWeekMinutes`.
  - `nextStep` says what to show when a draft is reopened.
- **Steps 2 and 3, the proposal** (P3-05, `lib/goalPlan.ts`):
  - `askPlan(goalId)` syncs, then asks; poll with `usePlanJob`;
  - the nodes arrive with the next sync, and `arrived(goal, jobId)` says when;
  - show the suggested milestones, then the weekly targets and first-week actions, inline, with "Looks right" / "Change";
  - tapping a line edits it through the repository layer, and it stays `suggested`.
- **Step 4** is the plan screen, which is P3-07. Until then, link to it or stub it.
- **Waiting:** the inline thinking state, not the loader. A plan takes 30–70 s, about 2 min when it's trimmed automatically.
- **Laptop offline:** "Needs the laptop", plus **Write a plan yourself**, which opens the plan screen empty (P3-07 builds that screen). **AI off:** "AI is off on the laptop".
- The four connection states and the dev states; screenshots in `artifacts/screens/p3-06/` at 360×800 and 1280×800, light and dark.

**Open for P3-06:**
- SCREENS §10.2's step 1 asks the hours question with quick replies. The conversation already does this (`HOURS_REPLIES`), so nothing new is needed.
- Within a step, "Change" goes back to the conversation with context kept. For the plan steps, the simplest version is Trim it / ask again (`askPlan(goalId)` makes a fresh proposal). If that doesn't fit what "Change" should mean, ask.
- `metadata.proposal.over_budget` and `trimmed` are there for the panel copy (P3-07), not for P3-06.

**Done when:** a goal goes from the first question to step 4 on the phone, and offline offers only Write a plan yourself.

---

## Working notes for Phase 3

- **Pulled-only tables (P3-01):** a table only the laptop writes gets `device_writes=False` in `TABLES` (`app/services/sync.py`) and goes in `PULL_TABLES` on the device (`src/lib/db.ts`), never in `SYNC_TABLES`. Add it to the test `TRUNCATE` in `tests/conftest.py` too, or its rows leak into other tests' pulls (P3-01 did that once).
- **A Dexie store version** needs an upgrade test in `src/lib/sync.test.ts` and the newest-version assertion bumped.
- **Goal plan logic changes in two places** (`services/goals.py`, `lib/goals.ts`). Change the Python first, run `uv run python scripts/goal_cases.py` from `backend/`, read the diff of `goals.cases.json`, then make the TypeScript match. `test_the_cases_file_is_up_to_date` fails until the file is regenerated.
- **Goal numbers change in two places too (P3-03):** `app/stats/goals.py` and `lib/goalStats.ts`, checked against `goalStats.cases.json`. Its numbers are written by hand in `scripts/goal_stats_cases.py` (with the sums in comments), because the SQL side needs a database. Change the Python first and regenerate the file (`uv run python scripts/goal_stats_cases.py`); both tests then run the cases. Keep the same order of operations on both sides so they round alike (`round_half_up` is `floor(x + 0.5)`, never Python's `round`).
- **The case tests run in UTC:** `test_goal_stats.py` passes `tz=UTC`, and `goalStats.test.ts` sets `process.env.TZ` for its file and puts it back after (Node honours the change at run time; the first test checks it).
- **Loading case rows into Postgres:** `tests/test_goal_stats.py` `load_world` inserts JSON rows table by table, converting strings by each column's Python type. Reuse it for later shared cases.
- **Real-model checks for the goal tasks (P3-04):** `scripts/goal_clarify_check.py` seeds `spark_e2e` (areas, one running goal), runs each turn as a real job through `Worker`, and writes the results file; it refuses any database not ending in `_e2e`. Run it with `$env:DATABASE_URL` set to `spark_e2e` (the scratch helper builds it from `.env` without printing it), then drop the database. Unreleased prompts can change in place; run `scripts/release_prompts.py` only once the check passes.
- **Real-model check for plans (P3-05):** `scripts/plan_goal_check.py` seeds its own world on `spark_e2e` (areas, trackers, open tasks, a running goal, six goals to plan), runs real `plan_goal` jobs, edits the tight plan by hand and presses Trim it. Run and drop it the same way as the conversation check. The script exits non-zero unless every plan passes and the over-budget path ran.
- **Testing a job that calls `generate` (not streamed)** uses `tests/test_pipeline.FakeOllama`. The streaming fake in `test_search` only answers streamed calls.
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
| D-102 | The goal conversation as built (P3-04): a draft goal node, turns written by the device |
| D-103 | Plan proposals as built (P3-05): labels not ids, hours from code, one retry past 10% over |
