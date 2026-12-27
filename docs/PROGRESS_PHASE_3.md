# Progress — Phase 3

The status board for **Phase 3** (goal guide and Google Calendar). **Read this first in a new session**, after `CLAUDE.md`.
- Phase 2's working notes (Ollama, writing an LLM task, job handlers, evals, seeding `spark_e2e`, screenshot passes) are in `docs/PROGRESS_PHASE_2.md`, and they all still apply.
- The notes for every phase (shell quirks, running the app, test hygiene) are in `docs/PROGRESS.md`.
- Ticket detail and acceptance criteria live in `docs/PHASE_3_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 3 ticket, in the same branch as the ticket.

**Last updated:** 2026-12-27. **P3-15** (Model evals for the goal tasks) is in review (#76): both models ran every case, and `gemma4:e4b` stays on all four tasks (D-115). Next is **P3-16**, the phone pass.

---

## Now

| | |
| --- | --- |
| Current phase | **3**: goal guide and Google Calendar (the Phase 1 and 2 gates passed, D-092) |
| Last ticket merged | **P3-14** The calendar grid (#75) |
| In review | **P3-15** Model evals for the goal tasks (#76) |
| In progress | Nothing |
| Next | **P3-16** Phone pass, screenshot pass, audit |
| Blocked tickets | Nothing: the OAuth client is in `.env` (Testing mode, 2026-12-25) |
| Dev database | At `0009_google_auth`; P3-14 adds **`0010_task_exceptions`**, so run `just migrate` now that it's merged |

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
10. **P3-14 (D-114, merged):** run `just migrate`, then restart Spark (`just serve`), or tasks can't sync. Open **Calendar**; give a goal a colour in its ⋯ menu, and a calendar one in Settings → Calendar. Then the ticket's own check: on the phone, with the laptop offline, move one day of a goal's action, and see it move in Google after the next sync. Look at `artifacts/screens/p3-14/` and the questions in DESIGN_REVIEW.
11. **P3-11 (D-111):** restart Spark (`just serve`) so the worker starts reading your calendar; Today then shows the day's events. In **Settings → Goals → Free time for goals**, set when goals can have time: the plans then count this week's free time (the window minus your events) instead of the typed hours. Look at `artifacts/screens/p3-11/` and the questions in DESIGN_REVIEW (events counting towards the path's five rows, the order of untimed tasks).
12. **P3-12 (D-112):** restart Spark (`just serve`) after the merge. Then give a task a time (Capture → Task, or tap it on Today) and it's in Google's **Spark** calendar within 10 minutes, or at once with **Sync calendar now**. The 2 weeks of real use start here: tell me about any event that shows up twice, disappears or moves by itself. Look at `artifacts/screens/p3-12/` and the questions in DESIGN_REVIEW. One choice to check: an event made all-day in Google keeps its new day in Spark but loses its time, so it leaves the Spark calendar.
13. **P3-13 (D-113):** after the merge, restart Spark and set **Settings → Goals → Free time for goals**; the next plan you open then shows a time for each action. Look at `artifacts/screens/p3-13/` and the questions in DESIGN_REVIEW. One limit to know: an action has one time for all its days, so with separate weekday and weekend hours an every-day action stays untimed.
14. **P3-15 (D-115, D-116):** check the new words in Weekly adjust: the note for a week with nothing done, and how a lighter week is described (DESIGN_REVIEW). Say if you want the conversation's missed dates worked on (follow-up 18).
15. **Still open from Phase 2** (not blocking): the blind sample in `docs/evals/blind-sample.md`, the eval sets, the DESIGN_REVIEW items from D-071 to D-091, and the import of your own journal.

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
| P3-11 | Calendar read: events on Today, busy hours | Done (D-111) | #72 |
| P3-12 | Calendar write: timed tasks to the Spark calendar and back | Done (D-112) | #73 |
| P3-13 | Time slots: a plan's actions placed in the free window (D-109) | Done (D-113) | #74 |
| P3-14 | The calendar grid: a new tab, day and week (D-109, D-110) | Done (D-114) | #75 |
| P3-15 | Model evals for the goal tasks | Done (D-115) | #76 |
| P3-16 | Phone pass, screenshot pass, audit | | |

---

## Follow-ups and known risks (Phase 3)

1. **Composed screens to review** (no design): the goals list's ⋯ menu and the goal page (P3-08, flagged), Weekly adjust (P3-09, flagged), Settings → Calendar (P3-10, flagged), calendar events in Today's path, a task's time field and sheet (P3-12, flagged), a plan's times (P3-13, flagged), the calendar (P3-14, flagged). Each ticket adds its screenshots to `docs/DESIGN_REVIEW.md`.
2. **Plan size on a CPU (measured in P3-05, D-103):** a plan takes 30–70 s on gemma4:e4b, and about 2 min when it's trimmed automatically. That's fine for one job. P3-06 shows the inline thinking state while it waits.
3. **Calendar is the first outward write:** a bug could duplicate or delete events in a real calendar. P3-12 writes to the Spark calendar only, every event carries `spark_task_id` so a rerun finds it, and it was checked against the real Google on a throwaway database (follow-up 16). The 2 weeks of real use are still to come.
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
16. **Calendar write (P3-12, D-112):**
   - A goal's weekly action whose days or length change (in Google, or its length in Today's sheet) changes the task only; the plan's target keeps its own. This week's numbers follow the task. The next adjust starts from the target.
   - A task finished before its time loses its event for that day (the rule "done removes its future event").
   - An event Google refuses (a 400) is skipped and logged, and tried again at each sync; Settings doesn't name it.
   - Each timed task more than 8 weeks ahead costs one extra request at the day's full read.
   - Disconnect leaves Spark's events in Google; switching off sending first takes them out. SETUP_CALENDAR says so.
17. **The calendar grid (P3-14, D-114):**
   - "Every week" onto another weekday changes the rule for past weeks too, so something done earlier this week on the old day may leave this week's count.
   - Moving a goal's action changes the task, not the plan's target (as follow-up 16 says); the next adjust starts from the target.
   - Changing the series' time in Google clears its one-day changes, there and in Spark. That's Google's own behaviour.
   - `exceptions` is one field, so if the phone and the laptop each change a different day of the same task while apart, the later save wins for both days.
   - Old entries in `exceptions` aren't tidied away; they do nothing and take a few bytes each.
   - The grid reads all tasks, completions and events on the device and filters by day, as Today does. Fine at this size.
18. **What the evals found on `gemma4:e4b` (P3-15, D-115).** The first three are fixed in code (D-116); the rest is open:
   - **A note can claim work that wasn't done.** In 3 of the 5 weeks with nothing done it said the work was "completed" (a06, a07, a25). **Fixed:** a line written by code.
   - **An open task is made twice.** In no plan did it link an open task by its label; in 10 of 27 it wrote the task's name as a new step. **Fixed:** `goal_proposals.task_named` links it by name.
   - **A lighter week's summary can be untrue.** Its own sum was over the free time in 14 of 25, so code scaled the week but kept the summary: "20 pages each day" for 14. The numbers check doesn't catch words: "Keep the easy runs", cut from 40 to 20 minutes. **Fixed:** code writes the summary (`goal_adjust.lighter_summary`).
   - **Dates and hours in the conversation.** It asked again after "by the end of June" and "within a year", took "an hour every evening" for one hour a week, and filled in 13 weeks nobody said in 3 cases. A new `goal_clarify` version could help; the person can correct the numbers on the plan screen.
   - **Light plans:** 72% of the hours on average, under half in 5 of 27.
   - `qwen3.5:4b` copied the note prompt's own example ("Book a gait check at the running shop") into 7 of 25 notes, for goals such as a thesis. Keep examples in future prompts from reading like answers.
9. **Plan proposals (P3-05, D-103):**
   - Plans come out light (about a third to three quarters of the hours given).
   - A first-week one-off sometimes repeats a weekly action.
   - Milestones count from the day the plan was proposed, not the day it starts. A plan started weeks later keeps its old dates; P3-07 could shift them on Start.

---

## Next-session briefing: P3-16

**Before:** P3-15 merged, `just migrate` run (the dev database was at 0009; P3-14 needs 0010), and `just serve` restarted. Branch `p3-16-phone-pass` from `main`. Read P3-16 in PHASE_3_PLAN, `docs/SETUP_PHONE.md`, `docs/SETUP_CALENDAR.md`, and the screenshot notes below.

**With the owner, on their phone** (they do the taps; write down what happens):
- A goal from the conversation to Start; Write a plan yourself while offline; pause and resume; Weekly adjust. Press **Trim it** once on the real model (follow-up 11).
- A timed task in both directions with Google; a goal's slots on the calendar grid, one day moved offline and seen in Google after the next sync (P3-14's check, not yet done as one piece); "Can't reach Google" while the laptop is offline.
- This is the owner's real data and calendar: Spark writes only to the **Spark** calendar, and nothing is deleted without asking.

**Without the owner:**
- Screenshots of every Phase 3 screen at 360×800 and 1280×800, light and dark, in each dev state (`?state=empty|offline|ai-working|error`), on `spark_e2e`. The `artifacts/shoot-p3-*.js` scripts cover most of them.
- The `web-design-guidelines` audit over the Phase 3 screens; fix what it finds or list it.
- The composed screens in `docs/DESIGN_REVIEW.md` (follow-up 1), gathered into one list for the owner.

**Done when:** the checklist passes on the phone and the audit's findings are fixed or listed. Then the Phase 3 gate: four weeks of one real goal, with the calendar in sync.

---
## Working notes for Phase 3

- **Evals for the goal tasks (P3-15):** cases in `tests/evals/sets/*.json`, checks in `tests/evals/goal_tasks.py`, the task list in `registry.py`. `scripts/eval.py run --task goal_clarify,plan_goal --model <m>` resumes where it stopped; both models over all 110 cases take a few hours, with Ollama running. `sets` rewrites `goal-sets.md` and `report` scores stored answers again, so run both after changing a check. A new prompt version needs a fresh run: move the old `runs/<task>/<model>.jsonl` aside, since cases already there are skipped.
- **Read the answers, not only the scores.** P3-15's first scores had unfair fails and lucky passes on both models. `test_goal_sets.py` answers every case with an ideal answer, so a case nobody can pass doesn't get in; add a test there for each check you change.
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
- **Real-Google check (P3-12):** `scripts/calendar_write_check.py` plays both sides on `spark_e2e` with `google_auth` and `calendar_sync` copied in (reading switched off, no tasks copied, so nothing of the owner's is sent). It stops at any write outside the Spark calendar and deletes what it wrote. Google answers times in the calendar's own zone, which is UTC for the Spark calendar, so compare moments, not strings. Drop `spark_e2e` straight after: it holds the token.
- **A fake Google that takes writes (P3-12):** `GoogleCalendar` in `tests/test_calendar_write.py` keeps whole events, lists them one occurrence at a time, and has `move`, `touch` and `delete` as the person's side. Its fixture checks every write for private words; P3-14's one-day changes are tested on it too.
- **Screenshots with a throwaway token (P3-12):** run the e2e API with its own `SPARK_API_TOKEN`, so the sign-in script holds nothing real. Rows seeded through `repo.create` need exactly the table's fields (areas take no `color` or `icon`), or the pill says "changes need a look".
- **Placement changes in two places (P3-13):** `services/goal_slots.py`, then `uv run python scripts/goal_slots_cases.py` from `backend/`, then `lib/goalSlots.ts`. The cases name their time zone (Python takes it as an argument, the vitest file sets `process.env.TZ`). `test_goal_slots.py` also checks every case against its events directly, so a wrong slot fails even when both sides agree on it.
- **Screenshots of a plan's times (P3-13):** `artifacts/shoot-p3-13.js` puts events straight into Dexie's `calendar_events` and saves the free window through `lib/settings.ts`, so no Google and no worker are needed.
- **A repeating task's days (P3-14):** ask `occurrences_on` / `occurrencesOn` for what's on a day, never `occurs_on` / `occursOn`, which know only the rule. Use the occurrence's `original` day for completions and Google. The shared cases are the `changed` section of `recurrence.cases.json`.
- **Real-Google check for one-day changes (P3-14):** `scripts/calendar_days_check.py`, run and cleaned up like `calendar_write_check.py`. Google lists changed instances last, past the first 250 rows, so bound a listing with `timeMax`.
- **Walking the calendar (P3-14):** `artifacts/seed-p3-14.js`, then `walk-p3-14.js` (drags, keys, sheet, swipe, offline) or `shoot-p3-14.js`. They fix the clock to the week of 2026-12-28 with `page.clock.setFixedTime`. Save a calendar colour through the API: the screen refreshes the device's copy, so one written straight into Dexie is lost.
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
| D-112 | Calendar write as built (P3-12): one builder for every event, `sent` to tell who changed what, the length and repeat come back, one occurrence stays in Google |
| D-113 | Time slots as built (P3-13): one time for all of an action's days, a full day's session moves, the next two weeks' events block, a 15-minute gap that can be changed |
| D-114 | The calendar grid as built (P3-14): four colours, six tabs, one-day changes kept by original day and synced both ways |
| D-115 | Model evals for the goal tasks (P3-15): `gemma4:e4b` stays on all four, no route changes; what it still gets wrong is follow-up 18 |
| D-116 | Three eval findings fixed in code: a fixed note for a week with nothing done, open tasks linked by name in plans, the lighter week described by code |
| D-109 | A calendar grid and plans placed at real times: new tickets P3-13 (time slots) and P3-14 (the grid, design first); evals and the phone pass become P3-15 and P3-16 |
