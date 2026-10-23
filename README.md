# Spark

A personal, local-first AI companion for self-improvement: a second brain that links my ideas to active research, a tracker I define myself, a journal, a goal guide, and weekly/monthly reviews, all on one shared data core.

Runs entirely on my laptop (FastAPI, Postgres + pgvector, Ollama). The Android phone uses an offline-first PWA that syncs over Tailscale.

> Status: Phase 1 (design complete, build starting). See [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Docs

| File | What's in it |
| --- | --- |
| [`docs/PRODUCT.md`](docs/PRODUCT.md) | What Spark does and why; principles; the five modules |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Topology, repo layout, API, offline sync, job queue, LLM layer, ingestion, research radar |
| [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) | Tables, columns and rules |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Phases and usage gates |
| [`docs/PROGRESS_PHASE_2.md`](docs/PROGRESS_PHASE_2.md) | Phase 2 status board: what's done, what's next, open follow-ups. Start here |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Phases 0–1, how we work, and working notes for every phase |
| [`docs/PHASE_1_PLAN.md`](docs/PHASE_1_PLAN.md) | Ordered tickets for Phase 1 |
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
git clone git@github.com:<you>/spark.git && cd spark
cp .env.example .env            # then fill in SPARK_API_TOKEN and EXPORT_DIR

# 2. Dependencies and database
just install
just db

# 3. Open the repo in VS Code and start Claude Code, then:
#    "Read CLAUDE.md and the docs, then start ticket P1-01 from docs/PHASE_1_PLAN.md."
```

Then: `just dev`, `just test`, `just lint`, `just migrate` (run `just` to list every recipe).

## Putting this scaffold on GitHub

```bash
cd spark
git init -b main
git add .
git commit -m "docs: initial scaffold, architecture and phase 1 plan"
gh repo create spark --private --source=. --push    # or create it on github.com and add the remote
```

Keep the repo **private** while it contains personal context, and keep real data (database, exports, journal files) out of it. Point `EXPORT_DIR` outside the repo.
