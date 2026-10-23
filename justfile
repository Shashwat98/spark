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

# API and Vite dev server together (Ctrl+C stops both)
dev:
    pnpm --dir frontend exec concurrently -k -n api,web "just api" "just web"

# API only, with reload
[working-directory: 'backend']
api:
    uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Vite dev server only
[working-directory: 'frontend']
web:
    pnpm dev

# The phone's app: build the PWA, then serve it with the API on :8000 (no reload).
# `tailscale serve` publishes :8000 on the tailnet over HTTPS (docs/SETUP_PHONE.md).
serve: build-web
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

# Apply database migrations
[working-directory: 'backend']
migrate:
    uv run alembic upgrade head
