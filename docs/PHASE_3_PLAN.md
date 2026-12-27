# Phase 3 Plan — Goal guide and calendar

Goal: a goal turns into a realistic plan through a short conversation, runs on Today as tasks and metric targets, and gets adjusted kindly each week. Google Calendar syncs both ways, so Spark knows how full the week really is and timed tasks show where the rest of the week lives (ROADMAP Phase 3; D-097).

Work through tickets **in dependency order**, one per Claude Code session where possible. Each ticket lists what "done" means. Tick the box when its acceptance criteria pass, tests are green and (for UI tickets) screenshots have been checked.

**UI sources of truth:** `SCREENS.md` (§10 Goal guide) and `design-system.md` > `DESIGN.md` > guessing (never; ask). Screens the specs don't cover (the goals list, the goal page, calendar events on Today, a task's time, the calendar in Settings, a plan's time slots) are composed from existing components and flagged in `docs/DESIGN_REVIEW.md`.

**Status (2026-12-22): draft for the owner's review.** The decisions below were settled with the owner as D-092 to D-097; the defaults in "Defaults to confirm" (D-098) stand unless the owner changes them.

---

## Before starting

### The gates
The owner confirmed the **Phase 1 and Phase 2 gates** passed (D-092), so Phase 3 starts now. The Phase 3 gate (below) is the first one checked without a later phase being built alongside it.

### Already there
- `nodes.type` already allows `goal`, `milestone` and `target`; `edges.type` has `supports_goal` and `part_of`; `tasks.goal_id`, `tasks.est_minutes` and `tasks.rrule` exist; `metrics.target` exists (`{"value", "per", "direction"}`); `events.kind` has `plan_committed` and `plan_adjusted`; the job queue reserves the kind `plan_goal`.
- The graph draws a goal as a diamond (design-system), and Think with me (P2-19) already streams a turn-by-turn conversation through the job row. The goal conversation reuses both.
- The summit still drawing for a finished goal uses the planet layer's summit point (`frontend/src/assets/sisyphus/README.md`).

### Decisions settled with the owner (2026-12-22)
1. **Gates (D-092):** Phase 1 and Phase 2 passed; Phase 3 starts.
2. **Weekly adjust lives on the goal page (D-093):** built in Phase 3, opened from the goal's page and offered by Today's companion note on Sundays. It asks "hours free next week" itself. Phase 4's weekly review adds the link from its last step (SCREENS §11.4).
3. **Hours (D-094):** each goal asks the hours you can give it (the 3–5 h / 6–8 h / 10 or more replies). Asked once, also **hours a week for all goals**, editable in Settings. "Fits your week" checks this goal against its own hours, and adds a line when all active goals together pass the week total. With the calendar connected, the week total is computed (D-097).
4. **Fit check (D-095):** the worker asks once for a lighter plan before you see one that doesn't fit. If it still doesn't fit, or your own edits push it over, the panel says "About {n} hours more than you have. Want me to trim it?" with [Trim it]. This reconciles PRODUCT ("back to the LLM before I see it") with SCREENS §10.3 (the over-budget state).
5. **Later weeks (D-096):** weekly targets become **recurring tasks** (an `rrule`) or **metric targets** that keep running on their own. One-off actions exist for the first week, and each Weekly adjust proposes the next week's (keep / change / skip). Skipping an adjust never stalls a goal.
6. **Google Calendar, both ways (D-097):** through the Google Calendar API with OAuth. The owner creates a free Google Cloud OAuth client once; the refresh token stays on the laptop.
   - **Reading:** events from the calendars you pick show on Today (read only) and count as busy time.
   - **Writing:** Spark tasks with a date **and a start time** go to a calendar named **Spark**, and changes come back.
   - **Only a task's title, date, time and length leave the laptop**: never its notes, and never node, journal or other private content. A test guards it, like the LLM router's.
   - The laptop syncs in the background. The phone never talks to Google, so capture still works offline.

### Defaults to confirm (D-098)
These follow from the specs and the decisions above. They stand unless the owner says otherwise.
1. **A plan is nodes (D-098a).** A plan is a `goal` node, plus `milestone` and `target` nodes linked to it with `part_of` edges, each with `metadata.plan_version`.
   - A proposal from the LLM is written like Distill's: nodes with `status = 'suggested'`.
   - **Start this plan** makes them `active` and creates the tasks and metric targets.
   - Start runs **on the device**, through the repository layer. This is so "Write a plan yourself" (SCREENS §10.2) works offline, start to finish. The server checks the result like any sync.
   - An adjust that changes the plan writes `plan_version + 1`. The old version's targets are archived, never deleted.
2. **Metric targets touch existing metrics only.** A plan never creates trackers or metrics; an action with no fitting metric becomes a task. Starting a plan remembers each metric's earlier `target` on the target node, and pausing or finishing the goal puts it back.
3. **"Done" hours are computed in SQL.** Done hours = `est_minutes` of the goal's task occurrences done that week, plus logged durations on its target metrics (each capped at its target). Planned hours = `est_minutes` of its tasks due that week, plus the targets' hours. The LLM only narrates these numbers.
4. **Free hours with the calendar:** asked once, a **free window** (e.g. weekdays 18–22, weekends 10–18; editable in Settings). This week's free hours = the window minus calendar events inside it, minus other goals' plans. Without the calendar, it is the typed week total.
5. **An existing task with the same intent is linked, not duplicated** (SCREENS §10.3). The plan job sees open tasks (titles and ids only) and may reuse one; the id is checked against real open tasks.
6. **At most 6 companion questions** in the conversation, then sensible defaults marked editable (DESIGN_REVIEW §A, confirmed here).
7. **Finishing a goal** shows the still boulder-on-summit drawing and "That's done." (DESIGN_REVIEW §A, confirmed here). A finished goal is `archived` with `metadata.finished_at`; pausing sets `metadata.paused_at`, needs no reason, and a paused goal's recurring tasks stop appearing until it resumes.
8. **A task gets an optional start time** (`tasks.start_time`, a `time`). Its length is `est_minutes` (default 30 min when sent to the calendar). Setting a time is a small field in the task sheet (composed, flagged).
9. **Calendar conflicts are last-write-wins**, comparing Google's `updated` time with the task's `updated_at`.
   - Deleting a Spark event in Google **unschedules** the task (clears its date's time); it never deletes the task.
   - An event you add to the Spark calendar in Google stays an event; it doesn't become a task.
   - Recurring Spark tasks go to Google as recurring events (the same `RRULE`); a done occurrence isn't written back.
   - Google events are read from 7 days back to 8 weeks ahead, expanded (`singleEvents`).
10. **No new dependency.** OAuth (installed-app loopback flow) and the Calendar API are plain HTTP over `httpx`; recurrence uses `python-dateutil` and `rrule`. Both are already approved.

---

## Build order

Tracks: **L** (LLM, worker), **B** (backend, sync, calendar), **S** (screens). B and L can run in parallel; screens need their APIs.

| # | Ticket | Track | Needs |
| --- | --- | --- | --- |
| P3-01 | Phase 3 schema: task times, calendar tables, goal metadata | B | — |
| P3-02 | Goal services: plan shape, start, pause, finish, versions | B | 01 |
| P3-03 | Fit and progress numbers (SQL + a shared device copy) | B | 02 |
| P3-04 | The goal conversation (`goal_clarify`) | L | 02 |
| P3-05 | Plan generation, auto-trim and Trim it (`plan_goal`) | L | 03, 04 |
| P3-06 | Goal guide: the conversation screen | S | 04 |
| P3-07 | The plan screen and Start this plan | S | 05, 06 |
| P3-08 | Goals list and goal page | S | 07 |
| P3-09 | Weekly adjust | S | 08 |
| P3-10 | Google Calendar: connect (OAuth) and pick calendars | B | 01 |
| P3-11 | Calendar read: events on Today, busy hours | B | 10, 03 |
| P3-12 | Calendar write: timed tasks to the Spark calendar and back | B | 11 |
| P3-13 | Time slots: a plan's actions placed in the free window | B, S | 07, 11, 12 |
| P3-14 | The calendar grid: week and day, events and timed tasks | S | 13 |
| P3-15 | Model evals for the goal tasks | L | 05, 09 |
| P3-16 | Phone pass, screenshot pass, audit | — | all |

P3-13 and P3-14 were added on 2026-12-25 at the owner's request (D-109): a plan's time should be visible in a full calendar grid. The owner answered the grid's open questions the same day (D-110): a fifth tab, today first on the phone with the week a tap away, colours chosen by hand.

---

### P3-01 · Phase 3 schema
- [x] Migration `0008`:
  - `tasks.start_time time null`, plus the server-owned `tasks.calendar` jsonb (`event_id`, `etag`, `synced_at`). Sync ignores `calendar` from devices, like `edges.reason`.
  - `calendar_events`: syncable, **written only by the laptop**. Columns: `calendar_id`, `event_id`, `title`, `starts_at`, `ends_at`, `all_day`, `busy`. The id is a uuid5 of (calendar, event, occurrence start).
  - Server-only `calendar_sync`: per calendar, the `syncToken`, the colour, whether it's read, last run and last error.
  - The `goal`, `milestone` and `target` metadata models (Pydantic) per D-098a.
- [x] `docs/DATA_MODEL.md` updated in the same commit; the dev database migrated in the ticket.
- [x] Sync tests: a device can't write `calendar_events` or `tasks.calendar`; `start_time` round-trips.

**Done (D-099):** migration `0008_phase3_schema`; the device store at version 4. The goal metadata models are defined; P3-02 lets devices write them.

**Done when:** the migration runs up and down on a copy, and sync refuses device writes to the laptop's calendar rows.

### P3-02 · Goal services
- [x] `services/goals.py` and its TypeScript twin in `src/lib/goals.ts`. They share a JSON case file, like wikilinks (`goals.cases.json`).
  - Build a plan from a proposal.
  - Validate it: every target belongs to a milestone and every task to the goal; hours are whole minutes ≥ 0.
  - **Start:** suggested → active; create the tasks (one-off for this week, recurring for targets); set metric targets, remembering the old ones; record a `plan_committed` event.
  - **Pause / resume / finish:** restore the metric targets; stop and restart the recurring tasks.
  - **New plan version** for an adjust: archive the replaced targets; record a `plan_adjusted` event.
- [x] Start works offline on the device and the laptop accepts its result. Starting twice is a no-op. An existing open task chosen by the plan is linked (`goal_id`), not copied.
- [x] Tests for each, including a plan started offline and synced, and pause putting back a metric's earlier target.

**Done (D-100):** a pure engine in both languages, `goals.cases.json` from `scripts/goal_cases.py`, and `repo.applyOps`. One-off actions are a third target kind, `once`.

**Done when:** the shared cases pass on both sides, and a plan started on the phone offline appears whole on the laptop after sync.

### P3-03 · Fit and progress numbers
- [x] `stats/goals.py` (SQL) and a device copy in `src/lib/goalStats.ts` (from Dexie, so the plan screen works offline), checked against the same cases:
  - planned hours a week for a plan;
  - the goal's own hours (`weekly_minutes`);
  - all active goals' planned total against the week total (D-094);
  - done hours for a week (D-098 #3);
  - "Week 2 of 13 · 3 of 5 this week".
- [x] Free hours: the typed week total, or the free window minus calendar busy time once P3-11 lands. Until then, the calendar part reads an empty table.
- [x] `GET /api/goals/{id}/fit` for the worker's prompts. The app computes its own.

**Done (D-101):** the week total is a server setting cached on the device (Settings → Goals); `goalStats.cases.json` from `scripts/goal_stats_cases.py`, with hand-written numbers both sides match. The free window waits for P3-11.

**Done when:** the cases agree on laptop and device, including a week with a goal paused midway.

### P3-04 · The goal conversation
- [x] `prompts/goal_clarify/v1.md`: one companion question per turn, toward outcome, timeframe, reason and weekly hours.
  - Quick replies come with each question (the weekly-hours question always offers 3–5 h / 6–8 h / 10 or more).
  - It stops at 6 questions and fills defaults marked `assumed`.
  - The output is validated: a question or done, replies, the fields known so far.
  - The prompt sees the person's areas, active goals and their hours, and (from P3-11) this week's calendar load as numbers.
- [x] A `goal_clarify` job per turn, streaming into the job row like Think with me (D-085), at priority 10. The conversation is kept on the draft goal node (`metadata.clarify`), so leaving and coming back resumes it.
- [x] Real-model check on `spark_e2e` (5 goals of different kinds); results in `docs/evals/goal_clarify-results.md`.

**Done (D-102):** a goal being talked through is a draft goal node (the owner's choice). The device writes the turns; the laptop's checks and fallback questions mean the model can't repeat or stall a conversation. 5 of 5 on gemma4:e4b.

**Done when:** a conversation reaches a complete goal in ≤ 6 questions for each of the 5 goals, and never asks for something it was already told.

### P3-05 · Plan generation and trim
- [x] `prompts/plan_goal/v1.md`, with a Pydantic schema:
  - 2–4 monthly milestones;
  - weekly targets with hours, each a recurring action (`rrule`, `est_minutes`) or a target on an **existing** metric (its id, value, per, direction);
  - the first week's one-off actions, each optionally reusing an open task id.
  - Ids and metric ids are checked against the database; anything invented fails validation (one retry with the error).
- [x] The worker writes the proposal as suggested nodes (D-098a). Then the fit check:
  - over budget → **one** `plan_goal` retry with a budget line ("fit in {n} hours"), before the person sees anything (D-095);
  - still over → stored as it is, marked over budget.
- [x] **Trim it** queues a trim of the current proposal, including the person's own edits.
- [x] Context sent to the model: the goal, its hours, other goals' plans, open tasks and live metrics (names, types, units). All private nodes are left out.
- [x] Real-model check (the same 5 goals): valid on the first or second try, every plan's hours computed and within budget after the retry or flagged. Results in `docs/evals/plan_goal-results.md`.

**Done (D-103):** the model refers to tasks and metrics by label, so nothing invented can be saved. Code works out the repeat rules and the hours. The automatic retry happens only when a plan is more than 10% over the goal's hours (the owner's choice). Trim it reads the person's edits. 7 of 7 on gemma4:e4b.

**Done when:** each of the 5 goals gets a valid plan, no invented ids survive, and the over-budget path is shown by a seeded tight week.

### P3-06 · Goal guide: the conversation screen
- [x] SCREENS §10.2:
  - full screen; "Step n of 4 · {name}" and the 4-segment bar;
  - turns styled like Think with me; 44 px quick replies; "Or type your answer…";
  - the footer caption;
  - steps 2 and 3 show the proposal inline with "Looks right" / "Change", and tapping a line edits it.
- [x] Waiting: the inline thinking state (not the loader). Laptop offline: "Needs the laptop" plus **Write a plan yourself**. AI off: "AI is off on the laptop".
- [x] The four connection states and the dev states; screenshots in `artifacts/screens/p3-06/`.

**Done (D-104):** the guide runs from + New goal to step 4. Change sends what you'd like changed to Spark (`plan_goal` v2, the owner's choice). With the laptop away, only Write a plan yourself is offered. It was walked end to end on the real model.

**Done when:** a goal goes from the first question to step 4 on the phone, and offline offers only Write a plan yourself.

### P3-07 · The plan screen and Start this plan
- [x] SCREENS §10.3:
  - caption and title;
  - the **Fits your week** panel (10 px bar, slack caption, the over-budget state with [Trim it], and the all-goals line from D-094);
  - milestones, Every week, This week's actions;
  - dashed accent panels before starting; tap a row for the edit sheet;
  - **Change something** goes back to the conversation with its context;
  - **Start this plan** shows the toast "Plan started".
- [x] Write a plan yourself: the same screen, empty and editable, startable offline.
- [x] After Start, this week's actions appear on Today, and the goal's diamond appears in the graph with its milestones (`part_of`).
- [x] Screenshots in light and dark at both sizes, for: a proposal, over budget, started, and written by hand.

**Done (D-105):** the plan screen at `/goals/$goalId`; lines added and removed by hand before Start; Start gives an undated linked one-off the plan's day so it's on Today; milestones in the graph, targets kept out. Also fixed a sync crash when a refused change expired a row that had arrived in the same batch.

**Done when:** a started plan's tasks show on Today on the phone, offline included, and the numbers match P3-03.

### P3-08 · Goals list and goal page
- [x] More → **Goals** (SCREENS §10.1): each goal with its weekly status line; **+ New goal**. The ⋯ menu has Pause / Resume (no reason, no guilt copy) and Finish (the summit drawing, "That's done.").
- [x] **Goal page** (not designed; composed, flagged):
  - the outcome and why;
  - this week's planned and done;
  - milestones with their months;
  - the plan's tasks and targets;
  - **Adjust this week** (P3-09); a link to the goal in Brain.
- [x] The "Coming in a later phase" placeholder for Goals goes away.

**Done (D-106):** the list with P3-03's status line and a Finished section; ⋯ with Pause / Resume, Finish (the summit drawing, Undo) and Delete for drafts, all offline with Undo; the goal page on `/goals/$goalId` once started (the plan screen before); Adjust this week disabled until P3-09.

**Done when:** pause, resume and finish work offline and sync, and the list's status line matches P3-03.

### P3-09 · Weekly adjust
- [x] SCREENS §10.4, opened from the goal page:
  - a companion note (`prompts/adjust_note/v1.md`) narrating SQL numbers, leading with what got done;
  - planned and done, with done / partly done ("3 of 5") / not started + **Carry over**;
  - "{planned} h planned · about {done} h done".
- [x] **Hours free next week:** asked here, defaulting to the free hours from P3-03 (calendar-aware once P3-11 lands). Less than planned shows a lighter-week card (`prompts/lighten_week/v1.md`) with [Use the lighter week] [Keep the full plan]; it never reduces the plan by itself.
- [x] **Next week's one-off actions** proposed (D-096), with keep / change / skip. Accepting writes a new plan version when targets change.
- [x] Sundays (laptop time zone): Today's companion note links to the adjust of each active goal ("Your goals' week is ready to look at"). It's a link, not a badge.
- [x] No crosses, no strikethrough, no "missed"; copy from SCREENS §15. Offline, the note and lighter-week card wait; carry over and next week's actions still work.

**Done (D-107):** Weekly adjust at `/goals/$goalId/adjust`, reviewing this week (Monday to Sunday); `adjust_note` narrates SQL numbers and proposes up to three one-offs, checked in code (no guilt, no counting what didn't happen, numbers only from the week); Carry over for one-offs; hours free default to P3-03's numbers; `lighten_week` gives the shape and code fits the sums; a lighter week is a kept plan version remembering its `full` shape, with Back to the full plan; Set up next week offline with Undo; Today links it on Sundays (the device's day). Real-model check 6 of 6.

**Done when:** a seeded 2-week goal can be adjusted on the phone, the lighter week is offered only when the hours drop, and nothing changes without a tap.

### P3-10 · Google Calendar: connect
- [x] The owner creates a Google Cloud project and an OAuth client of type "Desktop app"; `docs/SETUP_CALENDAR.md` walks through it. `.env` gets `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` (never committed).
- [x] The installed-app loopback flow:
  - Settings → Calendar → **Connect** opens Google's consent page in the laptop's browser, asking for the `calendar` scope only;
  - the token is stored server-only (`settings["google_calendar"]`), never synced, never exported;
  - **Disconnect** revokes the token and deletes it.
- [x] Pick the calendars to read; Spark creates (or finds) its own calendar named **Spark**.
- [x] Settings shows the state: connected as {calendar account}, last synced, or "Can't reach Google · will retry". Composed, flagged.
- [x] Tests with a mocked Google (`httpx.MockTransport`): connect, refresh, revoke, and an expired token parks the sync with a calm message.

**Done (D-108):** the OAuth app stays in Testing (the owner's choice), so an expired sign-in parks as "Google needs you to reconnect"; the token lives in its own table, `google_auth`, which the nightly backup leaves out (the owner's choice); PKCE and a single-use state, Google coming back to the API's own 127.0.0.1 callback; Connect refused off the laptop; calendars listed with read switches; Spark's calendar found (owned) or made; Disconnect revokes. Tests against a fake Google.

**Done when:** the owner connects from Settings on the laptop and sees their calendars listed. The phone shows the state but connects only from the laptop's browser.

### P3-11 · Calendar read
- [x] Worker schedule every 10 minutes while connected, plus on demand from Settings.
  - Incremental sync per calendar (`syncToken`; a full resync on 410), reading 7 days back to 8 weeks ahead, expanded.
  - Writes `calendar_events` (upsert; cancelled → tombstone).
- [x] Today's path shows the day's events in time order among the tasks, quiet and read only, with no actions (composed, flagged). All-day events go in one line at the top.
- [x] Busy time feeds P3-03's free hours and the goal prompts, as numbers.
- [x] Tests: incremental sync, cancelled events, the time zone (the laptop's), and recurring events expanded.

**Done (D-111):** the worker's loop reads every 10 minutes (no job rows), Sync calendar now reads in the request, an advisory lock between them; full reads the first time, after a 410 and once a day, incremental in between; rows found again by event id, cancelled and gone ones tombstoned, unchanged ones not rewritten; events on Today's path in time order with timed tasks (untimed tasks first), all-day events in one line, a timed task's time shown; **Free time for goals** (D-098d) built here: the window minus busy time replaces the typed hours, laptop and phone alike. Real read on a copy of the database: 5 events, then an empty incremental.

**Done when:** an event added in Google shows on the phone's Today within one sync cycle, and offline the phone still shows what it last had.

### P3-12 · Calendar write
- [x] A task with a date and a `start_time`, live, open and not paused, becomes an event in the Spark calendar. It carries the title, the time, `est_minutes` (default 30) and the recurrence. `extendedProperties.private.spark_task_id` ties the two so they never loop or duplicate.
- [x] Changes go both ways (D-098 #9):
  - Spark → Google on the task's sync;
  - Google → Spark from P3-11's read of the Spark calendar (time, date and title; LWW);
  - an event deleted in Google unschedules the task;
  - a task done, archived or deleted in Spark removes its future event.
- [x] **The privacy guard:** a single function builds every outgoing event, and a test proves it sends only title, date, time, length and recurrence. Nothing from `notes`, nodes or the journal.
- [x] Settings: "Send timed tasks to Google Calendar" (on). Turning it off removes Spark's future events.
- [x] Tests: create, edit both ways, delete both ways, recurring, a conflict decided by LWW, and no duplicate after a crash between write and save (idempotent through `spark_task_id`).

**Done (D-112):** built in `calendar_write`; a task's time is set in Capture → Task or by tapping it on Today. The owner's answers: the length and a series' repeat come back too; one occurrence changed in Google stays there until P3-14. Checked against the real Google (`scripts/calendar_write_check.py`). The 2 weeks of real use start at the merge.

**Done when:** a task timed on the phone offline appears in Google after the next sync, moving it in Google moves it on the phone, and 2 weeks of real use show no duplicates.

### P3-13 · Time slots for a plan (D-109)
A plan's time gets real places in the week, so it can be seen on the calendar grid (P3-14) and in Google (P3-12).
- [x] **The free window** (D-098d) is set in Settings → Goals. Built in P3-11 (D-111): weekdays and weekends, one range each, a server setting cached on the device. Reuse it; widen it to per-day ranges only if placement needs it.
- [x] **Placement is code, never the LLM** (numbers from SQL, D-098c). One function, `placeSlots`, in TypeScript (Start runs on the device, D-098a), with a Python twin for the worker's checks and tests:
  - inputs: the plan's weekly actions and first-week one-offs (each `est_minutes` and times a week), the free window, calendar events from the read calendars (Dexie, P3-11), and every other timed task;
  - output: for each action a weekday set and a `start_time` (a weekly action becomes an `rrule` with `BYDAY` and a time; a one-off gets a date and a time), spread across the week, never overlapping busy time or another goal's slot, at most one block per action a day;
  - what doesn't fit stays untimed (as today), and the plan's panel says so: "{n} actions have no time yet." No over-booking.
- [x] **The plan screen** shows each action's slot ("Mon, Wed, Fri · 19:00 · 45 min") and lets it be changed or cleared before Start. A per-plan switch, **Give these times in my week** (on), leaves everything untimed when off.
- [x] **Weekly adjust** keeps the slots; a lighter week shortens a slot instead of moving it. A new one-off from adjust is placed the same way.
- [x] Timed goal tasks go to Google through P3-12 like any timed task (title, date, time, length, recurrence only, D-097).
- [x] **Tests:** placement around events and other goals, spreading across days, nothing overlapping, what doesn't fit stays untimed, the laptop's and the device's time zone, the TS and Python twins agreeing on shared cases, and Start offline with the last events the device had.

**Done (D-113):** `services/goal_slots.py` and `lib/goalSlots.ts` with `goalSlots.cases.json` (three time zones, twelve made-up busy weeks); slots in the target's metadata until Start; the switch, the slot captions and the line sheet's day and time; the 15-minute gap, changed in Settings → Goals. Walked in the browser: a plan started offline with real times around seeded events. Not walked against the real Google: a slot is an ordinary timed task (P3-12).

**Done when:** a plan started on the phone shows its actions at real times that avoid the owner's events, and they appear in Google's Spark calendar after the next sync.

### P3-14 · The calendar grid (D-109)
A full calendar: the week (laptop) or the day (phone) as a time grid, showing Google's events and Spark's timed tasks together. Composed from the owner's answers (D-110) and existing components, flagged for review; the colour palette is approved by the owner before use.
- [x] **Where it lives (D-110):** a new tab, **Calendar** (the sixth, D-114), at `/calendar`, in the phone's tab bar and the desktop rail. SCREENS.md gets the new tab.
- [x] **The grid:** desktop shows the week (Monday to Sunday, D-107's weeks) with hours down the side; the phone opens on today, with a 7-day strip to change days, a swipe, and a choice to see the whole week (D-110).
- [x] **Colours by hand (D-110):** each goal and each read calendar can be given a colour, from a palette of new tokens in `design-system.md` (light and dark, no red, no blue). Propose the palette to the owner before using it. An all-day row at the top. The free window shaded lightly; the "now" line in blue (the companion colour's one allowed use besides suggestions, CLAUDE.md).
- [x] **What's on it:**
  - Google events from the read calendars: quiet blocks with title and time, read only, no actions (as on Today, P3-11);
  - Spark's timed tasks, goal slots marked with their goal's name and its chosen colour.
  - A done task shows done, never as missed. Nothing is ever red.
- [x] **Moving things** (Spark tasks only): drag to move and drag the bottom edge to change the length on desktop; on the phone, tap a block for a sheet with day, time and length. Writes `date`, `start_time` and `est_minutes` through the Dexie repository, works offline, Undo in a toast. A recurring task asks once: **This one** or **Every week** (D-110). This one needs a per-occurrence exception in the task's recurrence: a migration and DATA_MODEL change in this ticket, and P3-12 sends it to Google as a moved instance.
- [x] **Tap an empty slot** to add a task at that time (the capture sheet with the time filled; offline, no LLM).
- [x] **The plan screen** gets "See it in your week" before Start: the grid with the proposed slots dashed in the companion style, as suggestions are.
- [x] Every connection state (SCREENS §0): offline shows what the device last had, with the usual pill; "Can't reach Google · will retry" doesn't hide Spark's own tasks.
- [x] No new dependency: CSS grid and pointer events; `rrule` (npm) expands recurring tasks for the visible days.
- [x] **Tests:** layout of overlapping blocks, the all-day row, recurring tasks expanded on the right days, a move and its Undo, a move offline, the time zone, and keyboard moving for accessibility (arrow keys move 15 min). Screenshots at 360×800 and 1280×800, light and dark, every dev state.

**Done when:** the owner sees a goal's week laid out among their real events on the laptop and the phone, moves a slot on the phone offline, and it moves in Google after the next sync.

**Done (D-114):** built as listed. "This one" can also change the length or skip the day, and comes back from Google. The offline move on a phone and its arrival in Google were each checked (the browser offline against a throwaway server; one-day changes on the real Google), but not yet as one piece on the owner's phone: that's in P3-16.

### P3-15 · Model evals for the goal tasks
- [x] Eval sets under `backend/tests/evals/sets/` for `goal_clarify`, `plan_goal`, `adjust_note` and `lighten_week` (drafted by Claude, approved by the owner). Properties include valid output, ≤ 6 questions, plans within budget or flagged, no invented ids, notes leading with what got done, and no guilt words (the companion guard's list).
- [x] `gemma4:e4b` against `qwen3.5:4b` (as in P2-24); routes changed only on a full-set win. Results in `docs/evals/models.md`.

**Done when:** each goal task has a full-set result and a chosen model.

**Done (D-115):** 110 cases, both models on every one. `gemma4:e4b` stays on all four tasks (20/30, 11/28, 21/26, 18/26 kept, against 15, 9, 15, 17), so no route changes. Three of the things it got wrong are fixed in code (D-116); the rest is follow-up 18 in the tracker.

### P3-16 · Phone pass, screenshot pass, audit
- [ ] On the owner's phone: a goal from conversation to Start; Write a plan yourself offline; pause / resume; Weekly adjust; a timed task in both directions with Google; the goal's slots on the calendar grid, moved once offline; "Can't reach Google" while the laptop is offline.
- [ ] Screenshots of every Phase 3 screen in each dev state; the `web-design-guidelines` audit; the composed screens listed in `docs/DESIGN_REVIEW.md`.

**Done when:** the checklist passes on the phone and the audit's findings are fixed or listed.

---

## Phase 3 gate

One real goal has run for **4 weeks** on a generated plan, and the owner adjusted it at least once instead of abandoning it (ROADMAP). The calendar has synced both ways for those 4 weeks with no duplicate or lost event. Then write `PHASE_4_PLAN.md`.
