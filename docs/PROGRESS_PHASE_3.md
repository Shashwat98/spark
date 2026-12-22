# Progress — Phase 3

The status board for **Phase 3** (goal guide and Google Calendar). **Read this first in a new session**, after `CLAUDE.md`.
- Phase 2's working notes (Ollama, writing an LLM task, job handlers, evals, seeding `spark_e2e`, screenshot passes) are in `docs/PROGRESS_PHASE_2.md`, and they all still apply.
- The notes for every phase (shell quirks, running the app, test hygiene) are in `docs/PROGRESS.md`.
- Ticket detail and acceptance criteria live in `docs/PHASE_3_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 3 ticket, in the same branch as the ticket.

**Last updated:** 2026-12-22. `PHASE_3_PLAN.md` is drafted on `p3-plan`, with the owner's answers recorded as D-092 to D-097 and the defaults as D-098. Next: the owner reviews the plan (especially D-098), then **P3-01**.

---

## Now

| | |
| --- | --- |
| Current phase | **3**: goal guide and Google Calendar (the Phase 1 and 2 gates passed, D-092) |
| Last ticket merged | None yet (Phase 2 ended with P2-25, PR #57; #58 is its docs close-out) |
| In review | #61 `p3-plan`: the Phase 3 plan, decisions and trackers (docs only; builds on #58) |
| In progress | Nothing |
| Next | **P3-01** Phase 3 schema (briefing below) |
| Blocked tickets | **P3-10 to P3-12** need a Google Cloud OAuth client (owner, ~10 minutes; P3-10 writes the steps). Nothing else is blocked |
| Dev database | **`0007_link_suggestions`** (head); P3-01 adds `0008` |

**Waiting on you:**
1. **Review `docs/PHASE_3_PLAN.md`.** Mainly "Defaults to confirm" (D-098): a plan as nodes started on the device; targets only on existing metrics; how done hours are counted; the free window; calendar conflict rules. Say if any should change.
2. **Merge #58** (the P2-25 close-out); this branch builds on it.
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
| P3-01 | Phase 3 schema: task times, calendar tables, goal metadata | Next | |
| P3-02 | Goal services: plan shape, start, pause, finish, versions | | |
| P3-03 | Fit and progress numbers | | |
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

## Next-session briefing: P3-01

**Before:** `just db` (Docker Desktop running). Branch `p3-01-schema` from `main`, once `p3-plan` and #58 are merged.

**What to build** (PHASE_3_PLAN P3-01):
- Migration `0008`:
  - `tasks.start_time` and the server-owned `tasks.calendar`;
  - `calendar_events`, syncable but written only by the laptop;
  - server-only `calendar_sync`.
- The goal, milestone and target metadata models.
- Update `docs/DATA_MODEL.md` in the same commit, and migrate the dev database in the ticket.

**Where to look:**
- how `edges.reason` is ignored from devices: `backend/app/sync/` and D-068;
- how a server-written syncable row is refused from devices: `link_suggestions` is server-only, so follow the radar paper rules in DATA_MODEL instead;
- Dexie's schema in `frontend/src/lib/db.ts`, which needs `calendarEvents` (read only) and the task's `startTime`.

**Done when:** the migration runs up and down on a copy, sync refuses device writes to `calendar_events` and `tasks.calendar`, and `start_time` round-trips between devices.

---

## Working notes for Phase 3

(Added as tickets find them.)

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
