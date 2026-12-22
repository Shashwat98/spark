# Spark

[![CI](https://github.com/Shashwat98/spark/actions/workflows/ci.yml/badge.svg)](https://github.com/Shashwat98/spark/actions/workflows/ci.yml)

A personal, local-first AI companion for self-improvement: a second brain that links my ideas to active research, a tracker I define myself, a journal, and an AI companion, all on one shared Postgres core.

Everything runs on my laptop (FastAPI, Postgres + pgvector, and local LLMs through Ollama). My Android phone runs an offline-first PWA that syncs over Tailscale. No data leaves my machines.

| Today | Brain |
| --- | --- |
| ![Today screen: quick capture, tasks and one-tap tracker forms](docs/images/today.png) | ![Brain screen: knowledge graph centred on an idea, with its linked note](docs/images/brain.png) |

## What it does

- **Offline-first capture.** Logging, tasks, journal writing and quick capture work with no network. Every row gets a client-generated UUIDv7 and goes into an IndexedDB outbox. Changes sync by push/pull, with last-write-wins, a conflict log and tombstone deletes.
- **Trackers you design yourself.** Areas → trackers → metrics (yes/no, number, 1–5 scale, duration, choice, text). Metrics are versioned, never hard-deleted or retyped in place. Free-text quick logs ("played guitar for half an hour") are mapped onto metrics by the LLM, for one-tap confirmation.
- **Second brain.** Capture text, links and PDFs. A structure-aware chunker, map-reduce summaries and pgvector embeddings feed hybrid (full-text + vector) search and a "chat with my notes" feature that cites its sources.
- **Suggested links.** Nearest-neighbour candidates, then an LLM judge that gives a one-line reason. Suggestions show as dashed edges in a Sigma.js graph with Louvain topic clusters; keep or dismiss them, and ignored ones fade.
- **Research radar.** For each casual idea, the LLM writes a "research form" in technical terms. The radar uses it to query arXiv and Semantic Scholar on a schedule and to rank new papers against the idea.
- **Journal.** Private by default. Includes "Think with me" (the companion asks questions), "Distill to brain" (turns an entry into short linked notes) and an importer for old journal files.
- **Companion tone.** Warm and brief, with no guilt copy and no streak resets. Numbers always come from SQL; the LLM only puts them into words.

## How it's built

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2, uv.
- **Data:** Postgres 16 + pgvector in Docker, bound to localhost.
- **LLM layer:** Ollama through an OpenAI-compatible client. Request handlers never call the LLM: they enqueue a job, and a separate worker runs one at a time. Prompts are versioned files (`prompts/<task>/v<N>.md`), and every stored output is Pydantic-validated and records its prompt version and model. A per-task router can move a task to another model, and a tested guard keeps private content off external APIs.
- **Evals:** a harness compares local models (qwen3.5 4B, gemma4 e4b, llama3.1 8B) on each task, measuring validity, task-specific checks and latency, with a blind human-rated sample ([`docs/evals/models.md`](docs/evals/models.md)).
- **Frontend:** React, TypeScript, Vite, vite-plugin-pwa, Dexie, TanStack Query and Router, Tailwind v4, Sigma.js + graphology. API types are generated from the OpenAPI schema. Fonts are self-hosted, so the app renders offline.
- **Quality:** about 800 tests (pytest + Vitest). CI runs ruff, mypy, ESLint and tsc on every PR. Every screen is checked with Playwright screenshots at phone and desktop sizes, in light and dark mode.

## Status

Built in phases, each ending in a usage gate ([`docs/ROADMAP.md`](docs/ROADMAP.md)):

- **Phase 1** (core, tracker, sync, design system): done.
- **Phase 2** (second brain, journal, research radar, LLM features): done.
- **Phase 3** (goal guide and two-way Google Calendar sync): in progress ([`docs/PHASE_3_PLAN.md`](docs/PHASE_3_PLAN.md)).
- **Phase 4** (weekly reviews and companion memory): planned.

Design choices and their reasons are logged in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## Docs

| File | What's in it |
| --- | --- |
| [`docs/PRODUCT.md`](docs/PRODUCT.md) | What Spark does and why; principles; the five modules |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Topology, repo layout, API, offline sync, job queue, LLM layer, ingestion, research radar |
| [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) | Tables, columns and rules |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Phases and usage gates |
| [`docs/PROGRESS_PHASE_3.md`](docs/PROGRESS_PHASE_3.md) | Phase 3 status board: what's done, what's next, open follow-ups. Start here |
| [`docs/PROGRESS_PHASE_2.md`](docs/PROGRESS_PHASE_2.md) | Phase 2: working notes, follow-ups and decisions |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Phases 0–1, how we work, and working notes for every phase |
| [`docs/PHASE_1_PLAN.md`](docs/PHASE_1_PLAN.md), [`docs/PHASE_2_PLAN.md`](docs/PHASE_2_PLAN.md), [`docs/PHASE_3_PLAN.md`](docs/PHASE_3_PLAN.md) | Ordered tickets for each phase |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Decision log |
| [`docs/BACKUP.md`](docs/BACKUP.md) | What the nightly export writes, and how to restore the database |
| [`docs/SETUP_PHONE.md`](docs/SETUP_PHONE.md) | Tailscale, serving the app to the phone, installing it, and the offline checklist |
| [`docs/DESIGN_BRIEF.md`](docs/DESIGN_BRIEF.md) | Brief for UI design in Claude Design |
| [`docs/DESIGN_WORKFLOW.md`](docs/DESIGN_WORKFLOW.md) | Design → build → screenshot → audit pipeline; loading screen and quote rules |
| [`docs/DESIGN_REVIEW.md`](docs/DESIGN_REVIEW.md) | Design defaults to confirm, conflicts with earlier plans, gaps |
| [`DESIGN.md`](DESIGN.md) | Visual direction (Small Planet) and rules |
| [`design-system.md`](design-system.md) | Exact tokens, type, components, texture, loader geometry |
| [`SCREENS.md`](SCREENS.md) | Behaviour spec for every designed screen |
| [`CLAUDE.md`](CLAUDE.md) | Instructions for Claude Code |

## Prerequisites (laptop)

- Docker Desktop with the WSL2 backend (for Postgres; SearXNG later)
- [Ollama](https://ollama.com) with one instruction model and one embedding model pulled
- [uv](https://docs.astral.sh/uv/) and Python 3.12
- Node 20+ and pnpm
- [just](https://just.systems) (`winget install Casey.Just`), the task runner
- [Tailscale](https://tailscale.com) on the laptop and the phone

## Getting started

```bash
# 1. Clone and configure
git clone https://github.com/Shashwat98/spark.git && cd spark
cp .env.example .env            # then fill in SPARK_API_TOKEN and EXPORT_DIR

# 2. Dependencies and database
just install
just db

# 3. Migrate and run (API on :8000, Vite on :5173, plus the job worker)
just migrate
just dev
```

Also: `just test`, `just lint`, `just serve` (build the PWA and serve it for the phone; see [`docs/SETUP_PHONE.md`](docs/SETUP_PHONE.md)). Run `just` to list every recipe.

Real data (database, exports, journal files) stays out of this repo. Point `EXPORT_DIR` and `DATA_DIR` outside it.
