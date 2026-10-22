# Progress

Where Spark stands right now. **Read this first in a new session**, then the docs listed in `CLAUDE.md`.

- This file is the status board: what's done, what's next, what's waiting, and what's been flagged.
- Ticket detail and acceptance criteria live in `docs/PHASE_<N>_PLAN.md`; decisions live in `docs/DECISIONS.md`.
- Update this file at the end of every ticket, in the same branch as the ticket.

**Last updated:** 2026-10-22

---

## Now

| | |
| --- | --- |
| Current phase | **1** (core, tracker and design foundation) |
| Last ticket merged | P1-13 Login and Settings (PR #14) |
| In review | P1-14 Tracker builder and Track overview (branch `p1-14-tracker-builder`) |
| Next ticket | **P1-15 Today** (needs P1-12 ✓, P1-14); P1-17 Metric history and P1-18 Export are also unblocked |
| Blocked tickets | None. All Phase 1 design questions are answered (D-025 to D-039) |
| Waiting on you | Merge P1-14; review the composed screens and copy listed in DESIGN_REVIEW (D-048, D-050, D-051, D-052) |

---

## How we work

- One branch per ticket (`p1-NN-short-name`), small conventional commits, then Claude pushes after you say so, CI runs, and you merge on GitHub.
- Before calling a ticket done: `just lint` and `just test` pass, the ticket's boxes are ticked in the plan, and this file is updated.
- Repo: https://github.com/Shashwat98/spark (private). CI runs backend (lint, migrate, tests against a pgvector service) and frontend (lint, typecheck, tests).
- Commands: `just install`, `just db`, `just dev`, `just test`, `just lint`, `just migrate` (see `CLAUDE.md`).

---

## Phase 0 — Repo and local environment

Not formally closed. Enough is in place for backend and frontend work; the phone can't be tested until Tailscale is set up (P1-19 needs it).

| Item | Status |
| --- | --- |
| GitHub repo (private), scaffold committed | ✅ Done |
| Docker Desktop (WSL2) | ✅ Installed; `just db` runs Postgres 16 + pgvector |
| uv, Python 3.12 (via uv), Node 22, pnpm 10, just | ✅ Installed |
| `.env` | ✅ `POSTGRES_PASSWORD`, `DATABASE_URL` and `SPARK_API_TOKEN` set |
| Ollama | ⚠️ Installed (0.20.5); models not checked. Needed from Phase 2 |
| playwright-cli | ✅ Installed globally (0.1.22); its skill is in `.claude/skills/playwright-cli` |
| Tailscale on laptop and phone, `tailscale serve` | ❌ Not installed. Needed for P1-10's phone install and P1-19 |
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
| P1-04 | Tracking structure API | B | ✅ | #5 | API details in D-040 |
| P1-05 | Events API | B | ✅ | #6 | Rules in D-041 |
| P1-06 | Tasks API | B | ✅ | #7 | Rules in D-042 |
| P1-07 | Nodes API (unprocessed captures) | B | ✅ | #8 | Rules in D-043 |
| P1-08 | Sync endpoints | B | ✅ | #9 | Details in D-045; cursor gap fixed (migration 0002) |
| P1-09 | Design tokens, fonts, papyrus texture | F | ✅ | #10 | D-046; light ink-muted and line-strong darkened |
| P1-10 | App shell, primitives, connection states | F | ✅ | #11 | D-048. Offline start proven in Chrome; Android install waits for Tailscale |
| P1-11 | Sisyphus loader and quotes | F | ✅ | #12 | D-049; 14 quotes checked against full texts |
| P1-12 | Offline store and sync engine | F | ✅ | #13 | D-050; 10 offline logs → exactly 10 on the laptop |
| P1-13 | Login and Settings (minimal) | S | ✅ | #14 | D-051; session survives API and browser restarts |
| P1-14 | Tracker builder and Track overview | S | 🔄 | | Branch `p1-14-tracker-builder`; D-052; built offline on a phone-size screen, synced intact |
| P1-15 | Today | S | ⏳ | | Next |
| P1-16 | Quick capture sheet | S | ⏳ | | |
| P1-17 | Metric history | S | ⏳ | | |
| P1-18 | Export and backup | B | ⏳ | | |
| P1-19 | Phone setup, offline test, screenshot pass, audit | — | ⏳ | | Needs Tailscale |

**Phase 1 gate:** logged on 14 of 14 days, some of it offline on the phone, with no lost or duplicated entries.

### What exists so far

- **Backend** (`backend/`):
  - FastAPI app factory, settings from the root `.env`, async SQLAlchemy, and Alembic with one migration (`0001_core_tables`)
  - tables: `areas`, `trackers`, `metrics`, `events`, `tasks`, `nodes`, `edges`, `sync_conflicts`, `settings`, with `display_name` seeded as "Shash"
  - routes: `GET /health`, `POST /api/auth/login`, `GET /api/auth/session`, areas, trackers and metrics (P1-04), events (P1-05) and tasks with Today and "Still open" (P1-06) and node captures (P1-07) under `/api` (see ARCHITECTURE)
  - validation rules in `app/services/tracking_rules.py`, ready for sync to reuse
  - sync: `POST /api/sync/push` and `GET /api/sync/pull` (P1-08), with writers serialised so cursors never skip a row
  - 206 tests
  - every incoming timestamp is converted to UTC (`app/schemas/common.py`)
- **Frontend** (`frontend/`):
  - Vite + React + TypeScript + Tailwind v4, with a PWA stub (fonts precached)
  - design tokens (`src/styles/tokens.css`, generated from `design-system.md` and test-checked), the Tailwind theme, self-hosted Latin fonts, the papyrus texture (`components/PaperTexture.tsx`) and theme handling (`lib/theme.ts`)
  - a dev-only `/styleguide` page (`?probe=paper` and `?texture=off` for measurements)
  - the app shell (TanStack Router; tab bar on phones, rail on desktop), the primitives (buttons, AI actions, chips, inputs, stepper, moon scale, panels, list rows, sheet, toast, status pill, empty state, icons), connection state from a `/health` poll, the dev `?state=` switch, the PWA manifest and icons, and an offline-capable service worker
  - first-run Today and Track, "Coming in a later phase" Brain, Journal, Goals and Review, a More list, and a stub Settings
  - the loader files, still untouched, in `src/assets/sisyphus/`
  - the Sisyphus loader (`features/loader/`) with 14 verified quotes, shown on a slow cold start
  - the on-device store and sync engine (`lib/db.ts`, `lib/repo.ts`, `lib/sync.ts`): outbox, push/pull, client-side LWW, backoff, live pending count in the pill
  - Login (`/login`) and Settings (status, name, theme, levels per area; export waits for P1-18), backed by `GET/PATCH /api/settings`
  - the tracker builder on Track (`features/track/`), generated API types (`just api-types`)
  - 174 frontend tests; 214 backend tests
- **Not started:** the real screens (Today, capture, tracker builder, history, login, settings), and export.

### Follow-ups and known risks

1. ~~**Sync cursor gap (P1-08).**~~ Fixed: the `server_seq` trigger serialises writers with an advisory lock (migration 0002, D-045), proven by a two-connection test.
2. ~~**Never copy `server_seq` from a client row.**~~ Done: sync drops `server_seq` (and node `metadata`) from pushed rows before applying them (D-045).
3. **Undesigned screens** (login, Track overview, setup): composed from existing components in Phase 1 and designed properly later (D-037).
4. **Mockups:** exported to `design/mockups/` on request when a screen needs a visual comparison (D-037).
5. **Papyrus texture on a real phone (P1-19).** Measured with a 4× CPU throttle in P1-09: no scroll cost (D-046). Confirm on the phone once Tailscale is set up.
6. **Repeat rules on the phone (P1-12/P1-15).** Today is built from local data offline, so the frontend expands RFC 5545 rules with `rrule` (npm, approved in D-044). The backend's rules (D-042) are the reference to match; test both against the same cases.
7. ~~**Loader SVG orbit colour (P1-11).**~~ The loader inlines the drawing and strokes the orbit with `var(--ink-muted)` (D-049).
8. ~~**Router for P1-10.**~~ TanStack Router (D-047).
9. ~~**Taste skill.**~~ Not used (D-047): the specs are precise enough on their own.
10. **Install on Android (P1-10 done-when, P1-19).** The offline start is proven in Chrome (service worker, all routes, fonts); installing from the Tailscale URL and airplane mode on the phone wait for Tailscale.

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
