# Progress — Phase 3

The status board for **Phase 3** (goal guide and Google Calendar). **Read this first in a new session**, after `CLAUDE.md`.
- Phase 2's working notes (Ollama, writing an LLM task, job handlers, evals, seeding `spark_e2e`, screenshot passes) are in `docs/PROGRESS_PHASE_2.md`, and they all still apply.
- The notes for every phase (shell quirks, running the app, test hygiene) are in `docs/PROGRESS.md`.
- Ticket detail and acceptance criteria live in `docs/PHASE_3_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 3 ticket, in the same branch as the ticket.

**Last updated:** 2026-12-25. P3-10 is merged (#71). **P3-11** (Calendar read) is done and in review on `p3-11-calendar-read`. The calendar grid is planned (P3-13, P3-14; D-109, D-110).

---

## Now

| | |
| --- | --- |
| Current phase | **3**: goal guide and Google Calendar (the Phase 1 and 2 gates passed, D-092) |
| Last ticket merged | **P3-10** Google Calendar: connect (#71) |
| In review | **P3-11** Calendar read (PR number below) |
| In progress | Nothing |
| Next | **P3-12** Calendar write (briefing below) |
| Blocked tickets | Nothing: the OAuth client is in `.env` (Testing mode, 2026-12-25) |
| Dev database | Migrated to **`0009_google_auth`** (head) |

**Waiting on you:**
1. **The defaults in D-098** still stand unless you change them: a plan as nodes started on the device; targets only on existing metrics; how done hours are counted; the free window; calendar conflict rules.
2. **P3-03's choices (D-101)**, if you'd like any different: the week total is a server setting, set in **Settings → Goals** (composed; screenshots in `artifacts/screens/p3-03/`, flagged in DESIGN_REVIEW). The day a goal is paused or finished still counts in that week. A daily metric target counts each day as one of the "3 of 5". Limits (`at_most` targets) carry no hours.
3. **P3-04 (D-102):** read `docs/evals/goal_clarify-results.md` (five conversations on the real model). The copy to check: the fixed fallback questions ("By when would you like this to be true?", "How much time could you give this each week?", "And how many hours a week do you have for all your goals together?", "What makes this matter to you?"), the week-total replies "6 h / 10 h / 15 or more", and the defaults when nothing was said: 13 weeks, 4 h a week. The AI queue row names the job "Talking through a goal".
4. **P3-05 (D-103):** read `docs/evals/plan_goal-results.md` (seven plans on the real model). Plans use about a third to three quarters of the hours given, which is on the light side; say if you'd like the prompt to aim closer to your hours. The AI queue names the job "Drafting a plan".
5. **P3-06 (D-104):** look at `artifacts/screens/p3-06/` (the walk is `walk-*`, the states `m-*`/`d-*`) and the new copy listed in DESIGN_REVIEW. Change is built your way (say what to change; `plan_goal` v2).
6. **P3-07 (D-105):** look at `artifacts/screens/p3-07/` (`*-proposal`, `*-over`, `*-hand-*`, `*-started`, `*-today`, `*-brain`) and the copy listed in DESIGN_REVIEW. Two choices to check: Start gives a linked first-week task with no date the plan's day (so it's on Today), and a plan's targets stay out of the graph (only the goal and its milestones show).
7. **P3-08 (D-106):** look at `artifacts/screens/p3-08/` (the list `*-list`, the goal page `*-goal`, `*-goal-end`, `*-paused`, `*-finished`, and the walk `m-offline-light-menu*`, `*-paused-toast`, `*-finished`, `*-finished-toast`, `*-finish-undone`) and the questions in DESIGN_REVIEW: the drawing's size, a finished goal's week panel, and deleting an unstarted plan.
8. **P3-09 (D-107):** look at `artifacts/screens/p3-09/` (the adjust screen `*-adjust`, `*-adjust-end`, `*-back-to-full`; the walk `m-synced-light-chosen`, `*-tighter*`, `*-lighter-chosen`, `m-offline-light-set-up-toast`, `*-goal-after`; Today on a Sunday `*-today-sunday`) and the copy and questions in DESIGN_REVIEW. Read `docs/evals/adjust-results.md` (three weeks on the real model: the notes, next week's one-offs and the lighter weeks). One change from the plan: Sundays are the device's day, as Today's are.
9. **P3-10 (D-108):** connected on 2026-12-25. Your main calendar is the one switched on (there's no "Spark test"), which is fine while Spark only reads. Before P3-12 writes anything, real checks write only to the **Spark** calendar. Look at `artifacts/screens/p3-10/` and the questions in DESIGN_REVIEW.
10. **The calendar grid (D-110):** answered: a fifth tab, today first on the phone with the week a tap away, colours by hand, This one / Every week. P3-14 will show you a colour palette to approve.
11. **P3-11 (D-111):** restart Spark (`just serve`) so the worker starts reading your calendar; Today then shows the day's events. In **Settings → Goals → Free time for goals**, set when goals can have time: the plans then count this week's free time (the window minus your events) instead of the typed hours. Look at `artifacts/screens/p3-11/` and the questions in DESIGN_REVIEW (events counting towards the path's five rows, the order of untimed tasks).
12. **Still open from Phase 2** (not blocking): the blind sample in `docs/evals/blind-sample.md`, the eval sets, the DESIGN_REVIEW items from D-071 to D-091, and the import of your own journal.

---

## How we work (Phase 3)

Same rhythm as Phases 1 and 2:
- One branch per ticket (`p3-NN-short-name`) from an up-to-date `main`.
- At the end of a ticket: `just lint` and `just test`, screenshots for UI, tick the plan, a `D-0NN` entry, update this file.
- Push, open the PR, **add its number to this file before CI runs**, and wait for both CI jobs.
- The owner merges and replies "Merged. Go ahead".
- Ask before installing anything, pulling a model, or adding a dependency outside CLAUDE.md's list.
- Real-model, real-network and **real-Google** checks run against a throwaway database (`spark_e2e`), never the owner's dev data. Google checks run on a copy of the database and **write only to Spark's own calendar** (the owner has no test calendar; reading changes nothing in Google).

---

## Tickets

| # | Ticket | Status | PR |
| --- | --- | --- | --- |
| P3-01 | Phase 3 schema: task times, calendar tables, goal metadata | Done (D-099) | #62 |
| P3-02 | Goal services: plan shape, start, pause, finish, versions | Done (D-100) | #63 |
| P3-03 | Fit and progress numbers | Done (D-101) | #64 |
| P3-04 | The goal conversation (`goal_clarify`) | Done (D-102) | #65 |
| P3-05 | Plan generation, auto-trim and Trim it (`plan_goal`) | Done (D-103) | #66 |
| P3-06 | Goal guide: the conversation screen | Done (D-104) | #67 |
| P3-07 | The plan screen and Start this plan | Done (D-105) | #68 |
| P3-08 | Goals list and goal page | Done (D-106) | #69 |
| P3-09 | Weekly adjust | Done (D-107) | #70 |
| P3-10 | Google Calendar: connect (OAuth) and pick calendars | Done (D-108) | #71 |
| P3-11 | Calendar read: events on Today, busy hours | Done (D-111) | |
| P3-12 | Calendar write: timed tasks to the Spark calendar and back | | |
| P3-13 | Time slots: a plan's actions placed in the free window (D-109) | | |
| P3-14 | The calendar grid: a fifth tab, day and week (D-109, D-110) | | |
| P3-15 | Model evals for the goal tasks | | |
| P3-16 | Phone pass, screenshot pass, audit | | |

---

## Follow-ups and known risks (Phase 3)

1. **Composed screens to review** (no design): the goals list's ⋯ menu and the goal page (P3-08, flagged), Weekly adjust (P3-09, flagged), Settings → Calendar (P3-10, flagged), calendar events in Today's path, a task's time field, and the calendar in Settings. Each ticket adds its screenshots to `docs/DESIGN_REVIEW.md`.
2. **Plan size on a CPU (measured in P3-05, D-103):** a plan takes 30–70 s on gemma4:e4b, and about 2 min when it's trimmed automatically. That's fine for one job. P3-06 shows the inline thinking state while it waits.
3. **Calendar is the first outward write:** a bug could duplicate or delete events in a real calendar. P3-12 tests against a throwaway Google calendar first, and every outgoing event carries `spark_task_id` so a rerun finds it instead of adding another.
4. **Time zones:** goal weeks, Sundays and calendar days use the laptop's time zone, as Today's note does (D-089). On the phone, `goalStats.ts` uses the device's own days, as Today does.
5. **Draft goals (P3-04, D-102):** P3-06 must call `finishDraft` when a turn comes back done, and save the returned week total with `saveGoalWeekMinutes` (it needs the laptop, which the conversation has anyway). Done in P3-08: drafts read "Still talking it through", resume the guide, and can be deleted from ⋯ (a tombstone, with Undo). An unstarted plan left alone still can't be deleted.
6. **Goal numbers use the current plan version only (D-101):** after an adjust, an earlier week is counted with the new targets, and a resumed goal counts its paused days again. That's fine for "this week", and Weekly adjust reads this week before it writes the next version (P3-09). If history views ever need old weeks exactly, they'll need the version per week.
7. **Free hours with the calendar:** done in P3-11 (D-111): Free time for goals, and the week's total as the window minus busy time.
8. **Turn speed:** about 12 s a turn on gemma4:e4b; the first turn after the model loads took up to 70 s. P3-06 shows the question streaming in, so the wait reads as typing.
10. **The guide (P3-06, D-104):**
   - Passed steps are kept in `sessionStorage`, so after closing the app an unstarted plan opens at step 2 again.
   - In the walk, a plan put practice in twice, as a guitar-practice metric target and as a practice action. It came out 9 of 7 h, and the automatic retry didn't make it lighter. P3-07's Trim it and P3-15's evals should watch for that.
   - A Change can come out over budget; P3-07's panel shows that and offers Trim it.
11. **The plan screen (P3-07, D-105):**
   - Metric targets can't be added by hand yet (only milestones, weekly actions and this week's actions); a proposal's metric targets can be edited. P3-09's adjust or P3-16 could add them.
   - The goal page's side panel in Brain still lists a goal's targets as links (the canvas leaves them out).
   - Milestones drawn as the goal's diamond; a glyph of their own would need design-system §7.
   - Trim it on the plan screen wasn't run on the real model in this ticket (P3-05's check presses it on the laptop side); P3-16's phone pass should press it once.
12. **The goals list and goal page (P3-08, D-106):**
   - Undo (pause, resume, finish, delete a draft) is device only: `undoOf` writes back the fields a change set. If another device edits the same row in between, Undo overwrites those fields (last-write-wins), which is fine for one person.
   - The caption of a goal near a year long reads "52 weeks · December–December" (P3-07's caption names months, not years).
   - A finished goal is hidden in Brain (archived), so its page has no Brain link.
   - The dark theme follows the system only when a page loads, so a screenshot that switches the scheme mid-page stays light (`artifacts/shoot-p3-08.js` reloads instead).
13. **Weekly adjust (P3-09, D-107):**
   - On this laptop (no discrete GPU) a note or lighter week takes 20–35 s alone, and about 2 min while a browser, Vite and the API share the CPU. The screen shows "…" meanwhile, and the rest of it works.
   - A quiet week's note can still stretch a little ("The focus this week was on planning the path for your run" when nothing was done): kind, with no false numbers. P3-15's evals should score it.
   - Next week's one-offs that repeat the plan, even reworded, or run over two hours are dropped without a word, so a note can come with no proposals. Matching is by shared words (`_same` in `services/goal_adjust.py`).
   - A lighter week scaled to fit takes 5 minutes off everything alike. A metric's daily amount goes down in proportion (20 → 5 min of stretching a day in the check), which can read as very small.
   - The jobs are remembered per goal and week (the note) or per hours free (the lighter week) in `sessionStorage`, so a reload doesn't ask again, but a new session does.
   - Metric targets still can't be added by hand (follow-up 11); adjust adds only one-offs.
14. **Google Calendar connect (P3-10, D-108):**
   - **Weekly Reconnect** while the OAuth app is in Testing. P3-11's sync must treat `NeedsReconnect` as "wait", not an error, and the AI-style status pill shouldn't alarm.
   - The real round trip (consent, the callback, Spark's calendar made) was checked only as far as Google's sign-in page, which accepted the client and the loopback callback; the owner's first Connect completes it (Waiting on you 9).
   - A connect's `state` lives in the API process's memory for 10 minutes, so restarting the API mid-consent (uvicorn `--reload` in `just dev` saving a file) means pressing Connect again.
   - Connect is offered only where the page's own address is 127.0.0.1 or localhost. The laptop's browser on its Tailscale address gets the phone's message; open `http://127.0.0.1:8000` instead.
   - The callback's port is `API_PORT` (8000). If the API ever runs elsewhere, the callback follows it; nothing is registered in Google.
15. **Calendar read (P3-11, D-111):**
   - Events count towards the path's five rows, so a busy day puts tasks (and Still open) under "+n more". Asked in DESIGN_REVIEW.
   - The device reads all of `calendar_events` and filters by day (a few hundred rows at most for 9 weeks). If that ever grows, read by the `starts_at` index instead; the stored times mix `Z` and `+00:00`, so compare parsed times, not strings.
   - `busy_minutes` (the prompt's "{n} h of calendar events") still sums overlapping events twice; the free window's count takes their union.
   - The free window is weekdays and weekends, one range each. A connected calendar isn't required: without events it's just the window's hours.
   - The worker reads only while it runs (`just serve` and `just dev` start it). With only the API running, Sync calendar now still reads.
9. **Plan proposals (P3-05, D-103):**
   - Plans come out light (about a third to three quarters of the hours given).
   - A first-week one-off sometimes repeats a weekly action.
   - Milestones count from the day the plan was proposed, not the day it starts. A plan started weeks later keeps its old dates; P3-07 could shift them on Start.

---

## Next-session briefing: P3-12

**Before:** `just db`. Branch `p3-12-calendar-write` from `main` once P3-11 is merged. The owner is connected (Waiting on you 9). Real-Google checks run on a throwaway copy of the database (copy `google_auth` and `calendar_sync` with `pg_dump --data-only -t … | psql`, as P3-11 did) and **write only to the Spark calendar**, never another one; delete what the check wrote.

**What to build** (PHASE_3_PLAN P3-12, D-097, D-098h, D-098i):
- **The task's time on the phone first:** there's no way to set `start_time` in the app yet (D-098h: "a small field in the task sheet", composed and flagged). Without it nothing can be timed offline, which the "done when" needs.
- **The privacy guard:** one function builds every outgoing event (title, date, time, `est_minutes` default 30, the `rrule`, and `extendedProperties.private.spark_task_id`), and a test proves nothing else leaves, like the LLM router's guard. Nothing from `notes`, nodes or the journal.
- **Spark → Google** from the worker's calendar loop (`calendar_if_due` in `app/worker/runner.py`, next to the read): tasks with a date and a `start_time`, live, open, not paused. Keep `{event_id, etag, synced_at}` in `tasks.calendar` (server-owned, DATA_MODEL). Before inserting, look the task up by `privateExtendedProperty=spark_task_id=…` so a crash between write and save never duplicates.
- **Google → Spark:** read the Spark calendar too (P3-11's `calendar_read` skips `is_spark` now). Its events carry `spark_task_id`; a change to time, date or title updates the task (LWW: Google's `updated` against the task's `updated_at`), and a deleted event unschedules it (clears `start_time`; never deletes the task). Today already hides events with a `spark_task_id` and shows the task.
- **Removing:** a task done, archived, deleted or untimed removes its future event; a done occurrence of a recurring task isn't written back.
- **Settings:** "Send timed tasks to Google Calendar" (on); off removes Spark's future events.
- **Tests** against the fake calendar in `tests/test_calendar_read.py` (extend `FakeCalendar` with insert, patch, delete and the `privateExtendedProperty` lookup): create, edit both ways, delete both ways, recurring, LWW, no duplicate after a crash.

**Where P3-11 left things (D-111):**
- `app/services/calendar_read.py`: `sync(session, http, now=, tz=)` under an advisory lock; `window(now, tz)`; `_parse` reads `spark_task_id`. The worker calls it every 10 minutes; `POST /calendar/sync` calls it from Settings' **Sync calendar now**.
- `google.call` raises `Gone` on 410.
- On the device: `lib/calendarDay.ts` (`eventsOn(rows, day)`, `clock`), Today's `pathEntries` orders timed tasks and events together, and `taskCaption` shows a task's time.
- The free window (`settings.goal_free_window`, `stats.week_total`, `goalStats.weekTotal`) is P3-13's input too.

**Done when:** a task timed on the phone offline appears in Google after the next sync, moving it in Google moves it on the phone, and 2 weeks of real use show no duplicates.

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
- **Walking the guide end to end (P3-06):**
  - Setup: seed `spark_e2e` (the scratch `seed_p306.py`), then run the API on :8001, the worker and Vite on :5175, all as background tasks with `DATABASE_URL` on `spark_e2e`.
  - Sign in with a generated script, then delete it. Run `artifacts/walk-p306-a.js` (the conversation; it answers by what each question asks) and `walk-p306-b.js` (Change, both steps, the plan page), then `shoot-p3-06.js` for the states.
  - Each answer has to land before the next wait, or the script answers a question twice.
  - Afterwards: stop the tasks, and check port 5175, because Vite's node process can outlive its task. Then drop `spark_e2e` (`WITH (FORCE)` if a connection lingers).
- **Screenshots of the plan screen (P3-07):** the scratch `seed_p307.py` writes proposals through `to_plan` → `goals.build` → `goal_proposals.save` from fixed answers (no model), plus a draft, a running goal and a week total. `artifacts/shoot-p3-07.js` then shoots each state, writes a plan by hand through the screen, and starts one. The browser profile is in-memory, so `playwright-cli close` clears the device store before a fresh run.
- **Screenshots of the goals list and goal page (P3-08):** `artifacts/shoot-p3-08.js` seeds on the device itself: in Vite dev, `page.evaluate` can `import('/src/lib/goals.ts')` and the other modules, so `savePlan`, `startGoal(id, date)`, `pauseGoal` and `finishGoal` write rows as a phone does, and `syncNow` sends them to `spark_e2e`. No seed script on the laptop. Setup: the scratch `e2e.py` (create, `api` on :8001, drop; it builds the URL from `.env` without printing it) and Vite on :5175 with `SPARK_API`. The dev server has no service worker, so `setOffline(true)` only after a page has loaded, then move by clicking (a `goto` offline fails). A failed run can leave the seeded goals changed, so empty `spark_e2e` and `playwright-cli close` before running again.
- **A push batch in a test sends each row once, as the outbox does.** A test that sends a row twice and gets a later copy refused used to crash the push (D-105, now fixed). Node rows in tests should carry every column a device sends (`body`, `area_id`, `private`, `source_url`), or the database refuses a later change to them.
- **Testing a job that calls `generate` (not streamed)** uses `tests/test_pipeline.FakeOllama`. The streaming fake in `test_search` only answers streamed calls.
- **Real-model check for Weekly adjust (P3-09):** `scripts/adjust_check.py` seeds three started goals straight into `spark_e2e` with the ORM (targets need `rrule` in their metadata as well as on the task, or nothing counts as weekly), runs `adjust_note` and `lighten_week` through `Worker`, and writes `docs/evals/adjust-results.md`. Read the notes themselves, not just the pass count: the checks passed while a note said "You completed 0 of 11 planned items", which is how the counting guard and the numbers guard came about.
- **Screenshots with real jobs (P3-09):** the scratch `e2e.py` now has `worker` as well as `create`, `api` and `drop`. `artifacts/shoot-p3-09.js` waits up to 7 minutes for each job, because inference is slow with the browser open. Move the device's clock with `page.clock.setFixedTime(...)` (Today on a Sunday). Interaction shots are `fullPage`, because cards below the fold don't scroll into a viewport shot reliably.
- **A fake Google (P3-10):** `app/services/google_calendar.py` has `use_transport`, like `ingest/fetch.py`. `tests/test_calendar_connect.py`'s `FakeGoogle` answers the token, revoke, calendarList and calendars endpoints and checks the PKCE verifier against the challenge; set `google_client_id` and `google_client_secret` on `get_settings()` with `monkeypatch`. P3-11 and P3-12 can grow it (events, sync tokens, 410).
- **Screenshots of laptop-only state (P3-10):** mock the endpoint in the browser with `page.route('**/api/calendar/calendars', …)` and switch the JSON per state (`artifacts/shoot-p3-10.js`), so no real token is near a screenshot. A deferred `scrollIntoView` (300 ms) is needed after arriving on a route, because the router restores scroll after mount.
- **`npx vitest` broke in this session** ("Cannot read properties of undefined (reading 'config')" for every file), while `pnpm exec vitest` (what `just test` uses) works. Use `pnpm exec`.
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
| D-104 | The goal guide as built (P3-06): four steps, Change sends a note (`plan_goal` v2) |
| D-105 | The plan screen as built (P3-07): Fits your week, lines by hand, Start puts the week on Today |
| D-106 | The goals list and goal page as built (P3-08): one address per goal, Finish with Undo |
| D-107 | Weekly adjust as built (P3-09): this week, the model's shape with code's sums, a kept lighter version |
| D-108 | Google Calendar connect as built (P3-10): Testing mode with Reconnect, the token in its own table out of backups |
| D-110 | The calendar grid: the owner's answers (a fifth tab, today first on the phone, colours by hand, This one / Every week) |
| D-111 | Calendar read as built (P3-11): the worker's 10-minute read, events on Today's path, the free window for goals |
| D-109 | A calendar grid and plans placed at real times: new tickets P3-13 (time slots) and P3-14 (the grid, design first); evals and the phone pass become P3-15 and P3-16 |
