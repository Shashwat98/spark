# Spark task runner. Install just with: winget install Casey.Just
# Every recipe line is a single command so it runs the same in PowerShell and in CI's bash.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# List recipes
default:
    @just --list

# Install backend and frontend dependencies
install:
    uv sync --directory backend
    pnpm --dir frontend install

# Start Postgres + pgvector (Docker)
db:
    docker compose up -d db

# API, Vite dev server and the job worker together (Ctrl+C stops all three)
dev:
    pnpm --dir frontend exec concurrently -k -n api,web,worker "just api" "just web" "just worker"

# API only, with reload
[working-directory: 'backend']
api:
    uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# The job worker only (D-064): runs queued jobs, one LLM job at a time
[working-directory: 'backend']
worker:
    uv run python -m app.worker

# Vite dev server only
[working-directory: 'frontend']
web:
    pnpm dev

# The phone's app: build the PWA, then serve it with the API on :8000 (no reload), and run
# the job worker beside it (D-064). `tailscale serve` publishes :8000 on the tailnet over
# HTTPS (docs/SETUP_PHONE.md). Ctrl+C stops both.
serve: build-web
    pnpm --dir frontend exec concurrently -k -n api,worker "just serve-api" "just worker"

# The API and built PWA only, without the worker
serve-api:
    uv run --directory backend uvicorn app.serve:app --host 127.0.0.1 --port 8000

# Build the PWA into frontend/dist
[working-directory: 'frontend']
build-web:
    pnpm build

# Backend and frontend tests
test: test-backend test-frontend

[working-directory: 'backend']
test-backend:
    uv run pytest

[working-directory: 'frontend']
test-frontend:
    pnpm test

# ruff, mypy, eslint, tsc
lint: lint-backend lint-frontend

[working-directory: 'backend']
lint-backend:
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy

[working-directory: 'frontend']
lint-frontend:
    pnpm lint
    pnpm typecheck

# Regenerate the frontend's API types from the backend's OpenAPI schema
api-types:
    uv run --directory backend python scripts/export_openapi.py --out ../frontend/openapi.json
    pnpm --dir frontend exec openapi-typescript openapi.json -o src/lib/api-types.ts

# Import a folder of journal files (.md, .txt) as private entries (P2-18); add --dry-run to only see what would happen
import-journal folder *flags:
    uv run --directory backend python scripts/import_journal.py "{{join(invocation_directory_native(), folder)}}" {{flags}}

# Apply database migrations
[working-directory: 'backend']
migrate:
    uv run alembic upgrade head
