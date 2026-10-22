# Progress

Where Spark stands right now. **Read this first in a new session**, then the docs listed in `CLAUDE.md`.

- This file is the status board: what's done, what's next, what's waiting, and what's been flagged.
- Ticket detail and acceptance criteria live in `docs/PHASE_<N>_PLAN.md`; decisions live in `docs/DECISIONS.md`.
- Update this file at the end of every ticket, in the same branch as the ticket.

**Last updated:** 2026-10-22, after P1-14 merged (PR #15).

---

## Now

| | |
| --- | --- |
| Current phase | **1** (core, tracker and design foundation) |
| Last ticket merged | P1-14 Tracker builder and Track overview (PR #15) |
| In review | Nothing |
| Next ticket | **P1-15 Today** (all its dependencies are merged). P1-17 Metric history and P1-18 Export are also unblocked |
| Blocked tickets | None. All Phase 1 design questions are answered (D-025 to D-052) |
| Waiting on you | Review the composed screens and copy listed in `docs/DESIGN_REVIEW.md` (D-048, D-050, D-051, D-052). Not blocking. Set up Tailscale before P1-19 |

---

## How we work

- **One branch per ticket** (`p1-NN-short-name`) from an up-to-date `main`, small conventional commits.
- **Claude finishes a ticket by:**
  1. running `just lint` and `just test`;
  2. screenshotting UI work with `playwright-cli` (360×800 and 1280×800, light and dark, the dev states);
  3. ticking the ticket in `docs/PHASE_1_PLAN.md`, adding a `D-0NN` entry to `docs/DECISIONS.md` for anything settled along the way, and updating this file;
  4. pushing, then waiting for **both** CI jobs (backend and frontend) to finish green;
  5. reporting what changed, what was verified, and what needs the owner's review.
- **The owner merges the PR on GitHub** and replies "Merged. Go ahead" to start the next ticket.
- Ask before adding a dependency that isn't on CLAUDE.md's approved list. Ask before installing anything on the machine.
- Anything not designed is composed from existing components and listed in `docs/DESIGN_REVIEW.md` for review (D-037).
- Repo: https://github.com/Shashwat98/spark (private).

---

## Phase 0 — Repo and local environment

Not formally closed. Enough is in place for backend and frontend work; the phone can't be tested until Tailscale is set up (P1-19 needs it).

| Item | Status |
| --- | --- |
| GitHub repo (private), scaffold committed | ✅ Done |
| Docker Desktop (WSL2) | ✅ Installed; `just db` runs Postgres 16 + pgvector |
| uv, Python 3.12 (via uv), Node 22, pnpm 10, just | ✅ Installed |
| `.env` | ✅ `POSTGRES_PASSWORD`, `DATABASE_URL` and `SPARK_API_TOKEN` set |
| playwright-cli | ✅ Installed globally (0.1.22); its skill is in `.claude/skills/playwright-cli` |
| Ollama | ⚠️ Installed (0.20.5); models not checked. Needed from Phase 2 |
| Tailscale on laptop and phone, `tailscale serve` | ❌ Not installed. Needed for the phone install (P1-10 done-when) and P1-19 |
| **Gate:** phone opens the laptop's tailnet URL on mobile data | ❌ Not yet |

---

## Phase 1 — Core, tracker and design foundation

Plan: `docs/PHASE_1_PLAN.md`. Status key: ✅ merged · 🔄 in review or in progress · ⏳ not started.

| # | Ticket | Track | Status | PR | Notes |
| --- | --- | --- | --- | --- | --- |
| P1-01 | Monorepo skeleton and tooling | — | ✅ | #1 | `just` replaces make (D-024); `.gitattributes` keeps LF |
| — | Phase 1 decisions and doc cleanup | — | ✅ | #2 | D-025 to D-038; root duplicate docs removed; CI actions on Node 24 |
| P1-02 | Database, migrations, syncable mixin | B | ✅ | #3 | `server_seq` set by trigger; tests use a separate `spark_test` DB |
| P1-03 | Single-user auth | B | ✅ | #4 | Stateless signed cookie, 400 days (D-039) |
| P1-04 | Tracking structure API | B | ✅ | #5 | D-040 |
| P1-05 | Events API | B | ✅ | #6 | D-041 |
| P1-06 | Tasks API | B | ✅ | #7 | D-042 |
| P1-07 | Nodes API (unprocessed captures) | B | ✅ | #8 | D-043 |
| P1-08 | Sync endpoints | B | ✅ | #9 | D-045; cursor gap fixed (migration 0002) |
| P1-09 | Design tokens, fonts, papyrus texture | F | ✅ | #10 | D-046; light ink-muted and line-strong darkened |
| P1-10 | App shell, primitives, connection states | F | ✅ | #11 | D-048. Offline start proven in Chrome; Android install waits for Tailscale |
| P1-11 | Sisyphus loader and quotes | F | ✅ | #12 | D-049; 14 quotes checked against full texts |
| P1-12 | Offline store and sync engine | F | ✅ | #13 | D-050; 10 offline logs → exactly 10 on the laptop |
| P1-13 | Login and Settings (minimal) | S | ✅ | #14 | D-051; session survives API and browser restarts |
| P1-14 | Tracker builder and Track overview | S | ✅ | #15 | D-052; built offline on a phone-size screen, synced intact; outbox ordering bug found and fixed |
| P1-15 | Today | S | ⏳ | | **Next.** See the P1-15 briefing below |
| P1-16 | Quick capture sheet | S | ⏳ | | Needs P1-15 |
| P1-17 | Metric history | S | ⏳ | | Unblocked |
| P1-18 | Export and backup | B | ⏳ | | Unblocked; Settings' "Export everything" waits for it |
| P1-19 | Phone setup, offline test, screenshot pass, audit | — | ⏳ | | Needs Tailscale |

**Phase 1 gate:** logged on 14 of 14 days, some of it offline on the phone, with no lost or duplicated entries.

### What exists so far

- **Backend** (`backend/`), 214 tests:
  - FastAPI app factory, settings from the root `.env`, async SQLAlchemy 2, Alembic migrations `0001_core_tables` and `0002_serialise_server_seq`.
  - Tables: `areas`, `trackers`, `metrics`, `events`, `tasks`, `nodes`, `edges`, `sync_conflicts`, `settings` (`display_name` seeded as "Shash").
  - Routes: `GET /health`; under `/api` (D-038), all needing auth except login:
    - auth
    - areas, trackers and metrics (with `new-version` and `versions`)
    - events
    - tasks (with `complete` and `today`)
    - nodes (captures)
    - settings
    - sync push and pull

    See ARCHITECTURE §3.
  - Domain rules live in `app/services/` (e.g. `tracking_rules.py`) and are shared by the REST routes and sync.
  - Every incoming timestamp is converted to UTC (`app/schemas/common.py`).
  - `scripts/export_openapi.py` feeds `just api-types`.
- **Frontend** (`frontend/`), 174 tests:
  - Vite, React, TypeScript, Tailwind v4, TanStack Router and Query, Dexie with dexie-react-hooks, and vite-plugin-pwa. The shell, fonts and icons are precached, so the app opens offline.
  - Design foundation:
    - `src/styles/tokens.css` (generated from `design-system.md` and test-checked)
    - self-hosted Latin fonts
    - the papyrus texture (`components/PaperTexture.tsx`)
    - themes (`lib/theme.ts`)
  - Primitives in `components/`:
    - Button and AIAction
    - Chip and ChipGroup
    - TextField and TextArea
    - Stepper and MoonScale
    - Panel and ListRow
    - Sheet, Toast and StatusPill
    - Switch and DayPicker
    - EmptyState, Illustrations, icons and ScreenHeader
  - The shell (`app/AppShell.tsx`): tab bar on phones, 88 px rail on desktop, the dev `?state=` switch, the loader on a slow cold start.
  - Connection state (`lib/connection.ts`): a `/health` poll plus the sync engine feed the pill.
  - Device store and sync (`lib/db.ts`, `lib/repo.ts`, `lib/sync.ts`): row + outbox in one transaction, push/pull, client-side LWW, backoff. Rows re-queue in place.
  - Screens:
    - Track: the builder and overview (`features/track/`)
    - Login (`features/auth/`)
    - Settings (`features/settings/`)
    - the Sisyphus loader (`features/loader/`, 14 verified quotes)
    - "Coming in a later phase" Brain, Journal, Goals and Review
    - More
    - a first-run **stub of Today** (`features/today/TodayPage.tsx`, replaced in P1-15)
  - API types generated from OpenAPI (`src/lib/api-types.ts`, used through `src/lib/types.ts`).
- **Not built yet:** Today, the quick capture sheet, metric history and export.

### Follow-ups and known risks

1. ~~Sync cursor gap~~: fixed (migration 0002, D-045).
2. ~~Never copy `server_seq` from a client row~~: done (D-045).
3. **Undesigned screens** (login, Track overview, setup) are composed and flagged; real designs come later (D-037).
4. **Mockups:** export them to `design/mockups/` on request, when a screen needs a visual comparison (D-037).
5. **Papyrus texture on a real phone (P1-19).** Fine with a 4× CPU throttle (D-046); confirm on the phone.
6. **Repeat rules on the phone (P1-15).** Today is built from local data, so the frontend expands RFC 5545 rules with `rrule` (npm, approved in D-044, **not installed yet**). The backend's `app/services/tasks.py` (D-042) is the reference; test both against the same cases (Mon/Wed/Fri, `starts_on`, "Still open" only for one-off tasks).
7. ~~Loader orbit colour~~, ~~router~~, ~~taste skill~~: done (D-047, D-049).
8. **Install on Android (P1-10 done-when, P1-19).** Waits for Tailscale.
9. **Export button.** Settings shows it disabled until P1-18 builds `POST /api/export` (D-031, D-051).
10. **Rejected changes.** They're kept in the device's `rejected` table and counted in the pill ("2 changes need a look"), but there's no screen yet to review or retry them. Consider one with P1-19.

---

## P1-15 briefing (Today)

Spec: `SCREENS.md` §2, plus D-026, D-029, D-033, D-034 and D-036. What already exists to build on:

- **Data:** read with `dexie-react-hooks` (`useLiveQuery`) from `getDB()`; write through `lib/repo.ts` (`create`, `update`, `remove`, `restore`). Never call the API for synced data.
- **Trackers due today (D-026):** daily every day, weekly on its day, chosen days on those days. The first 6 are panels; the rest, and all "whenever" trackers, go behind "Log more". The structure loader is in `features/track/data.ts` (`loadStructure`).
- **Logging controls by type (§2.4):**
  - number: `Stepper`, using `options.step`
  - duration: `Chip` quick amounts from `options.quick_minutes`, default 15/30/45/Other, stored in seconds
  - scale: `MoonScale`
  - choice: equal-width `ChipGroup`
  - yes/no: "Yes" / "Not today" chips
  - text: an inline field

  Every change saves immediately, debounced 400 ms, as a `metric_log` event with `value_num` or `value_text`. Event rules are in D-041.
- **Tasks:**
  - Today's tasks, then "Still open" (earlier one-off tasks), then at most one upcoming recurring line.
  - Completing writes a `task_done` event (recurring tasks carry `payload.occurrence_date`). A one-off task's status becomes `done`.
  - Undo tombstones the event and reopens the task.
  - Install `rrule` and mirror `app/services/tasks.py`.
- **Header:** the greeting by local time plus `useDisplayName()` (`lib/settings.ts`); the date; the day dial with ring and "now" only (D-033); the `StatusPill`.
- **Companion note (D-034):** canned, non-numeric lines, and "Welcome back. No catching up needed: let's just log today." after 3+ days away (keep a last-opened date on the device).
- **Consistency caption:** "3 days this week · best run 12", computed locally; nothing when there's no history. The level line ("· Level 4") uses P1-17's XP rule: +10 per log, +20 per task, level = floor(sqrt(XP / 100)). Share one helper with P1-17.
- **Dock:** the quick-log field ("What happened?"); Enter saves a `quick_log` event, with the toast "Logged" and Undo. The capture "+" opens the sheet in P1-16, so leave a TODO.
- **Backdating:** "log for yesterday" (SCREENS doesn't say how; propose and flag).
- **Done when:** a full day's logging takes under a minute; screenshots in every state.

---

## Handover notes for a new session

- **Tool paths in Claude's Bash shell.** They aren't on PATH there (the owner's VS Code terminal is fine). Prefix commands with:
  `export PATH="$PATH:/c/Users/singh/AppData/Local/Microsoft/WinGet/Links:/c/Program Files/Docker/Docker/resources/bin:/c/Users/singh/AppData/Roaming/npm"`
  That covers `just`, `docker` and `playwright-cli`.
- **Running the app:**
  - `just dev` runs the API (:8000) and Vite (:5173); Vite proxies `/api` and `/health`.
  - To restart only the API (for session tests), run `just api` and `just web` separately.
  - Run them as background tasks and stop them afterwards. A leftover uvicorn can keep port 8000 busy; find it with `Get-NetTCPConnection -LocalPort 8000`.
- **Signing a test browser in:** `POST /api/auth/login` with `SPARK_API_TOKEN` read from `.env` inside a generated script. **Never print the token**, and delete the generated script afterwards.
- **Dev-only switches:**
  - On every screen: `?state=empty|offline|ai-working|error`.
  - `?loader=show|still` forces the loader.
  - On `/styleguide`: `?sheet=open`, `?toast=show`, `?texture=off` and `?probe=paper`.
  - `window.spark` exposes `{ repo, sync, db }` in dev, for offline tests (e.g. `window.spark.repo.create("events", …)`).
- **Offline tests:** use playwright-cli's `run-code` with `page.context().setOffline(true|false)`. Locators: prefer `getByRole(..., { exact: true })`, because labels like "Choice 1" also match "Remove choice 1". `run-code` can't `import` Node modules, so inline any data.
- **Screenshots** go in `artifacts/screens/<ticket>/` (gitignored). Full-page shots draw fixed elements (the tab bar) mid-page; that's a screenshot quirk, not a bug.
- **Test data hygiene:** backend tests use a separate `spark_test` database, recreated on each run, and frontend tests use `fake-indexeddb`. Manual tests write to the owner's **dev** database, so tombstone anything created (`window.spark.repo.remove` + `syncNow`). Right now the dev database holds no live areas, trackers, metrics or events; tombstones only.
- **After changing the API,** run `just api-types` and commit `src/lib/api-types.ts`.
- **Shell quirks on this machine:**
  - Bash sometimes fails to parse long commands with several heredocs and mixed quotes. Use the Write tool for files, or one heredoc per command.
  - Python printing non-ASCII to the console needs `PYTHONIOENCODING=utf-8`.
  - Sources downloaded for checking (e.g. quotes) go in the scratchpad and are only searched as data.

---

## Phase 2 — Second brain, journal and research radar

⏳ Not started. `docs/PHASE_2_PLAN.md` gets written once the Phase 1 gate passes. Needs Ollama models chosen by evals.

## Phase 3 — Goal guide

⏳ Not started.

## Phase 4 — Reviews and companion

⏳ Not started.

---

## Decisions made so far

D-001 to D-023 were settled before the build. Recorded since (details in `docs/DECISIONS.md`):

| ID | Decision |
| --- | --- |
| D-024 | `just` is the task runner (Windows dev machine) |
| D-025 | Tracker cadence: daily, weekly, chosen days or whenever, with `cadence_days` |
| D-026 | Today shows trackers due today, first 6 as panels, the rest under "Log more"; no pin flag |
| D-027 | Per-type metric settings live in `metrics.options` |
| D-028 | A quick log attached to a tracker stores `payload.tracker_id` |
| D-029 | Recurring tasks get `starts_on`; only one-off tasks carry into "Still open" |
| D-030 | `display_name` is editable only while the laptop is reachable; theme is per device |
| D-031 | Phase 1 export is the laptop export ("Needs the laptop" offline) |
| D-032 | Thought capture has an Idea/Note toggle; no linking until Phase 2 |
| D-033 | Phase 1 day dial: ring and "now" only |
| D-034 | Phase 1 companion note: canned lines plus "Welcome back" |
| D-035 | Loader holds ~2.5 s once shown; quotes avoid the last 3 |
| D-036 | Small UI rules: 5 s toasts, reduced motion, four connection states, error pill, placeholders, "N" shortcut |
| D-037 | Housekeeping: sisyphus path, single copy of docs, key frames final, approved dependencies |
| D-038 | REST endpoints live under `/api` |
| D-039 | Single-user auth with a stateless signed session cookie |
| D-040 | Tracking API details: units, targets, labels, tombstones, versioning once |
| D-041 | Events API rules: accepted kinds, value checks, archived metrics, UTC timestamps |
| D-042 | Tasks API rules: one-off vs repeating, day-level rules, completion, Today and Still open |
| D-043 | Nodes API in Phase 1: notes, ideas and links, server-owned metadata, title from first line |
| D-044 | `rrule` (npm) approved for repeat rules in the frontend |
| D-045 | Sync: serialised writers, LWW rules, per-change savepoints, Phase 1 synced tables |
| D-046 | Design foundation: darker light ink-muted and line-strong, live SVG texture, Latin fonts, resolved data-theme |
| D-047 | TanStack Router for routing; no taste skill |
| D-048 | App shell as built: composed icon and More, breakpoints, /health reachability, --scrim token, SW fallback |
| D-049 | Loader and quotes: 14 verified quotes, one-clock motion proven against the key frames, layout, cold start |
| D-050 | Offline store and sync engine: Dexie tables, repository, push/pull rules, schedule, pill lines |
| D-051 | Login and Settings: login doesn't gate the app, settings API, rows, composed parts flagged |
| D-052 | Tracker builder: one-screen builder, sketch hidden, starter check-in, reordering, outbox ordering fix |
