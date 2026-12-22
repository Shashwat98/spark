# CLAUDE.md

Guidance for Claude Code working in this repository.

## What this is

**Spark** is a single-user, local-first AI companion for self-improvement: a second brain (knowledge graph linking my ideas to active research), a user-defined tracker, a journal, a goal guide, and a review layer, all on one shared Postgres core. The laptop runs everything (FastAPI, Postgres, Ollama); the Android phone runs an offline-first PWA that syncs over Tailscale.

Before non-trivial work, read in this order:
0. `docs/PROGRESS_PHASE_3.md` — where Phase 3 stands: last ticket merged, next ticket (with its briefing), open follow-ups, Phase 3 notes. Then `docs/PROGRESS_PHASE_2.md` for Phase 2's working notes (Ollama, the LLM layer, evals, seeding) and follow-ups, and `docs/PROGRESS.md` for Phase 0–1, how we work, and the working notes for every phase (shell quirks, running the app, test hygiene)
1. `docs/PRODUCT.md` — what and why
2. `docs/ARCHITECTURE.md` — how
3. `docs/DATA_MODEL.md` — tables and rules
4. `docs/DECISIONS.md` — settled choices; don't relitigate without saying so
5. `docs/ROADMAP.md` and the current `docs/PHASE_<N>_PLAN.md` — what to build next
6. For any UI work: `SCREENS.md`, `design-system.md`, `DESIGN.md` (repo root), `frontend/src/assets/sisyphus/README.md`, and `docs/DESIGN_REVIEW.md` for open design questions

**Current phase: 3** (goal guide and Google Calendar; the Phase 1 and 2 gates passed, D-092). Work from `docs/PHASE_3_PLAN.md`, one ticket at a time, following its build-order table. Before a ticket that depends on an unanswered **Phase 3** item in `docs/DESIGN_REVIEW.md`, stop and ask.

## Non-negotiables

- **Capture never depends on the LLM or the network.** Logging, tasks, journal writing and quick capture must work offline on the phone. Never put an LLM call or a server round-trip in the capture path.
- **No LLM call inside a request handler.** Enqueue a job; the worker calls Ollama. Interactive features poll or stream the job result.
- **Client-generated UUIDs** for every syncable row. Never rely on server-generated ids for them.
- **Events are append-only** in normal use; deletes are tombstones (`deleted_at`). No hard deletes on syncable tables.
- **Metrics are never hard-deleted or retyped in place.** Type change = new version with `supersedes`.
- **Every stored LLM output is Pydantic-validated.** Prompts live in `prompts/<task>/v<N>.md`; never edit a released version, add a new one. Jobs record prompt name, version and model.
- **Private content never routes to an external API.** Enforced in `backend/app/llm/router.py` with a test.
- **Only a task's title, date, time, length and recurrence go to Google Calendar** (D-097): never notes, nodes or journal text. One function builds every outgoing event, guarded by a test. The phone never talks to Google; the laptop's worker syncs.
- **Numbers come from SQL, never from the LLM.** The LLM only narrates computed findings.
- **Companion tone in all user-facing copy:** warm, brief, no guilt, no streak resets, no red failure states for missed days.

## Stack

- Backend: Python 3.12, uv, FastAPI, SQLAlchemy 2 (async, asyncpg), Alembic, Pydantic v2, pytest, ruff, mypy
- DB: Postgres 16 + pgvector (Docker)
- Frontend: React + TypeScript + Vite, vite-plugin-pwa, Dexie, TanStack Query, Tailwind v4 (theme from `design-system.md`), Vitest, pnpm
- LLM: Ollama (native) via an OpenAI-compatible client
- Graph view (Phase 2): Sigma.js + graphology, with graphology-communities-louvain (D-065)
- Phase 2 (D-062), each added by the ticket that first needs it: openai, httpx (runtime), pgvector, trafilatura, pymupdf, pyyaml, python-multipart; react-markdown. Already added: openai, httpx, pgvector, pyyaml, trafilatura, pymupdf (1.x, D-075), react-markdown (10.1.0, D-080), sigma (3.0.3), graphology (0.26.0) and graphology-communities-louvain (2.0.2) (D-081); python-multipart turned out unneeded (uploads stream the raw body)
- Phase 3 (D-097): Google Calendar API and OAuth over `httpx`, recurrence with `python-dateutil` and `rrule`; no new dependency
- Also approved (D-024, D-037, D-044, D-047, D-050): python-dateutil, APScheduler, `@fontsource-variable/fraunces`, `@fontsource-variable/commissioner`, openapi-typescript, uuidv7, rrule (npm), TanStack Router (D-047), dexie-react-hooks, fake-indexeddb (dev only) (D-050), ESLint, concurrently, just

Ask before adding a dependency outside this list.

## Commands

The task runner is `just` (D-024; install with `winget install Casey.Just`). Recipes live in the root `justfile` and run the same in PowerShell and in CI. Run them from the repo root.

```bash
just install                     # uv sync (backend) + pnpm install (frontend)
just db                          # docker compose up -d db: Postgres + pgvector
just dev                         # API (uvicorn --reload, :8000) + Vite dev server (:5173) + job worker
just serve                       # build the PWA and serve it with the API on :8000, plus the worker (the phone's app; docs/SETUP_PHONE.md)
just worker                      # the job worker alone (D-064)
just test                        # backend pytest + frontend vitest (test-backend / test-frontend)
just lint                        # ruff, mypy, eslint, tsc (lint-backend / lint-frontend)
just migrate                     # alembic upgrade head
just import-journal <folder>     # journal files (.md, .txt) into private entries; --dry-run first (D-084)
just api-types                   # regenerate frontend/src/lib/api-types.ts from the API's OpenAPI schema
cd backend; uv run alembic revision --autogenerate -m "msg"
```

Backend tests need Postgres running (`just db`). They never touch the dev database: each run drops and recreates `<db>_test` (e.g. `spark_test`) and migrates it to head.

## Conventions

- Domain logic in `backend/app/services/`; routers stay thin. Services take a session and plain types, never FastAPI objects.
- One SQLAlchemy model file per table group; Pydantic API schemas in `schemas/`.
- Schema change = Alembic migration **and** an update to `docs/DATA_MODEL.md` in the same commit.
- A settled design choice that changes = new entry in `docs/DECISIONS.md`.
- Frontend: feature folders under `src/features/`; all reads/writes of syncable data go through the Dexie repository layer in `src/lib/`, never straight to the API.
- API types for the frontend are generated from FastAPI's OpenAPI schema; don't hand-write them.
- Tests alongside each ticket. Sync, metric versioning, the private-routing guard and the chunker must have tests.
- Conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Small commits per ticket.

## UI and design

- **Source-of-truth order:** `SCREENS.md` and `design-system.md` > `DESIGN.md` > Claude Design mockups > the taste skill > your defaults. Never guess a screen's behaviour; if the specs don't cover it, ask.
- Use only the tokens in `design-system.md`. No red anywhere; no green or orange status colours. Blue is only for the companion (its words, suggestions, dashed suggested links, the "now" marker) and the focus ring. Control borders use `line-strong`.
- Fonts (Fraunces, Commissioner) are self-hosted and precached. Never load fonts or assets from a CDN at runtime; the app must render offline.
- No-guilt copy: never "missed" or "overdue"; use "Still open". Undo instead of confirmation dialogs. See `SCREENS.md` §15 for copy.
- Every screen handles the four connection states from `SCREENS.md` §0 (synced, syncing, laptop offline, AI working; D-036).
- Screens that aren't designed (login, Track overview, setup) are composed from existing components; flag them for review in the ticket summary.
- Don't create `tools/make_frames.py`; the loader uses the key frames as given.
- After building or changing a screen, use `playwright-cli` to screenshot it at 360×800 and 1280×800, light and dark, and in each dev state (`?state=empty|offline|ai-working|error`). Fix differences from the design before marking the ticket done. Screenshots go in `artifacts/screens/`.
- Run the `web-design-guidelines` audit when a feature's screens are complete, not mid-build.
- Loading-screen quotes must follow the rules in `docs/DESIGN_WORKFLOW.md` (traceable, public-domain translations, no known misattributions).

## Working style

- Start each session by stating which ticket you're on and its acceptance criteria.
- If a ticket is ambiguous or conflicts with the docs, stop and ask instead of guessing.
- When a ticket is done: run tests and lint, tick its box in the plan, update the current phase's tracker (`docs/PROGRESS_PHASE_3.md`: status, PR, notes, follow-ups, the next ticket's briefing) in the same branch, and summarise what changed and anything deferred.
- Don't build ahead of the current phase. Leave a `# TODO(phase-N):` note instead.

## Environment notes

- Postgres listens on `127.0.0.1:5432` only. The app is reachable from the phone through `tailscale serve`, never via a public port.
- Ollama runs natively at `http://localhost:11434`. The GPU is modest: one LLM job at a time; slow is acceptable.
- Real data lives in Postgres and in `EXPORT_DIR`, never in this repo. Never commit `.env`, exports, dumps or personal data.
