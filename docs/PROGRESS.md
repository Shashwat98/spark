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
| Last ticket merged | P1-08 Sync endpoints (PR #9) |
| In review | P1-09 Design tokens, fonts, papyrus texture (branch `p1-09-design-tokens`) |
| Next ticket | **P1-10 App shell, primitives, connection states** (needs a routing decision, follow-up 8); P1-18 Export can also start |
| Blocked tickets | None. All Phase 1 design questions are answered (D-025 to D-039) |
| Waiting on you | Merge P1-09; pick a router for P1-10 (follow-up 8); decide on the taste skill (follow-up 9) |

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
| P1-09 | Design tokens, fonts, papyrus texture | F | 🔄 | | Branch `p1-09-design-tokens`; D-046; light ink-muted and line-strong darkened |
| P1-10 | App shell, primitives, connection states | F | ⏳ | | Next. Needs a router (follow-up 8); phone install needs Tailscale |
| P1-11 | Sisyphus loader and quotes | F | ⏳ | | |
| P1-12 | Offline store and sync engine | F | ⏳ | | |
| P1-13 | Login and Settings (minimal) | S | ⏳ | | Login screen composed, designed later |
| P1-14 | Tracker builder and Track overview | S | ⏳ | | Track overview composed, designed later |
| P1-15 | Today | S | ⏳ | | |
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
  - a placeholder home page that shows `/health`
  - the loader files, still untouched, in `src/assets/sisyphus/`
  - 16 tests
- **Not started:** the app shell and primitives, Dexie and sync, every screen, and export.

### Follow-ups and known risks

1. ~~**Sync cursor gap (P1-08).**~~ Fixed: the `server_seq` trigger serialises writers with an advisory lock (migration 0002, D-045), proven by a two-connection test.
2. ~~**Never copy `server_seq` from a client row.**~~ Done: sync drops `server_seq` (and node `metadata`) from pushed rows before applying them (D-045).
3. **Undesigned screens** (login, Track overview, setup): composed from existing components in Phase 1 and designed properly later (D-037).
4. **Mockups:** exported to `design/mockups/` on request when a screen needs a visual comparison (D-037).
5. **Papyrus texture on a real phone (P1-19).** Measured with a 4× CPU throttle in P1-09: no scroll cost (D-046). Confirm on the phone once Tailscale is set up.
6. **Repeat rules on the phone (P1-12/P1-15).** Today is built from local data offline, so the frontend expands RFC 5545 rules with `rrule` (npm, approved in D-044). The backend's rules (D-042) are the reference to match; test both against the same cases.
7. **Loader SVG orbit colour (P1-11).** The original loader SVGs stroke the orbit in the old `#6B5638`; inline them with `var(--ink-muted)` so they pick up the new token.
8. **Router for P1-10.** The app shell needs client-side routing and no router is on the approved list. Options: React Router, or TanStack Router (same family as TanStack Query). Decide before P1-10.
9. **Taste skill.** DESIGN_WORKFLOW recommends `minimalist-ui` from taste-skill, but it no longer exists there; only `design-taste-frontend` (marked experimental) remains. Decide whether to install it, with its dials low, before the component work in P1-10.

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
