# Progress

Where Spark stands right now. **Read this first in a new session**, then the docs listed in `CLAUDE.md`.

- This file is the status board: what's done, what's next, what's waiting, and what's been flagged.
- Ticket detail and acceptance criteria live in `docs/PHASE_<N>_PLAN.md`; decisions live in `docs/DECISIONS.md`.
- Update this file at the end of every ticket, in the same branch as the ticket.

**Last updated:** 2026-10-23. P2-07 merged (#32, D-073). P2-08 is in review: the chunker, map-reduce summaries and embeddings (D-074). The Phase 1 gate (14 days of logging) runs alongside.

---

## Now

| | |
| --- | --- |
| Current phase | **2** (second brain, journal and research radar), built while the **Phase 1 gate** runs (D-060) |
| Last ticket merged | P2-07 Ingestion and link previews (PR #32) |
| In review | **P2-08** Chunker, summaries, embeddings (D-074), branch `p2-08-chunker` (PR #33) |
| Next | **P2-09** PDFs and attachments |
| Phase 1 gate | Day 1 of 14 (logging began 2026-10-23). A bug found while logging comes before the next Phase 2 ticket |
| Blocked tickets | None. The Phase 2 design defaults are confirmed (D-066) |
| Waiting on you | 1. Review and merge the P2-07 PR, then restart `just serve` (the dev database is already at `0004`): the worker reads your 2 unprocessed captures (an idea and a YouTube link) on start. Look at `artifacts/screens/p2-07/` for the capture sheet's preview. 2. When convenient: the P2-05 screenshots in `artifacts/screens/p2-05/` and its flagged copy in DESIGN_REVIEW; quitting Ollama with `just serve` running to see "Synced · AI paused" on the phone (P2-25 repeats this). 2. Run `just serve` whenever you want the phone to sync, and log daily. 3. If not done yet: reinstall Spark on the phone for the new icon, and rename the tracker "Check-in-Laptop-Rename" back to "Check-in". 4. When you have time (not blocking): the backdating proposal (D-053), the audit and loader questions (D-057, D-058) and the composed details in `docs/DESIGN_REVIEW.md` (D-048, D-050 to D-058) |

---

## How we work

- **One branch per ticket** (`p2-NN-short-name`; `p1-NN` in Phase 1) from an up-to-date `main`, small conventional commits.
- **Claude finishes a ticket by:**
  1. running `just lint` and `just test`;
  2. screenshotting UI work with `playwright-cli` (360×800 and 1280×800, light and dark, the dev states);
  3. ticking the ticket in the current `docs/PHASE_<N>_PLAN.md`, adding a `D-0NN` entry to `docs/DECISIONS.md` for anything settled along the way, and updating this file;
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
| Ollama | ✅ 0.40.8 with an instruction model and an embedding model (D-067) |
| Tailscale on laptop and phone, `tailscale serve` | ✅ `spark` and `oneplus-nord-4`; https://spark.tail0f1784.ts.net serves `just serve` (D-057) |
| **Gate:** phone opens the laptop's tailnet URL on mobile data | ✅ The phone installed and synced from https://spark.tail0f1784.ts.net (P1-19) |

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
| P1-15 | Today | S | ✅ | #17 | D-053; a full day is 13 taps; backdating proposed and flagged |
| P1-16 | Quick capture sheet | S | ✅ | #18 | D-054; an offline share reached the laptop once, unprocessed (in Chrome; the phone waits for Tailscale) |
| P1-17 | Metric history | S | ✅ | #19 | D-055; numbers match a hand-checked SQL query |
| P1-18 | Export and backup | B | ✅ | #20 | D-056; a scheduled export's dump restored into a fresh DB with identical rows; CSVs parse cleanly. Restore steps in `docs/BACKUP.md` |
| P1-19 | Phone setup, offline test, screenshot pass, audit | — | ✅ | #21 | D-057; installed on the phone; entries arrive exactly once; the conflict test logged and resolved; 268 screenshots; audit fixes in |

**Phase 1 gate:** logged on 14 of 14 days, some of it offline on the phone, with no lost or duplicated entries.

### What exists so far

- **Backend** (`backend/`), 269 tests:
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
    - export (`POST /api/export` and `GET /api/export`)

    See ARCHITECTURE §3.
  - Domain rules live in `app/services/` (e.g. `tracking_rules.py`) and are shared by the REST routes and sync.
  - Every incoming timestamp is converted to UTC (`app/schemas/common.py`).
  - `scripts/export_openapi.py` feeds `just api-types`.
  - Export and backup (`app/export/`, D-056): Markdown, CSV and JSON plus a `pg_dump` run inside `spark-db`, written to `EXPORT_DIR` (`C:/Users/singh/spark-export`). Nightly (first chance after 03:00) via APScheduler in the API process, and from Settings. See `docs/BACKUP.md`.
- **Frontend** (`frontend/`), 308 tests:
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
    - Settings (`features/settings/`), with "Export everything" and the last export (`lib/export.ts`)
    - the Sisyphus loader (`features/loader/`, 14 verified quotes)
    - "Coming in a later phase" Brain, Journal, Goals and Review
    - More
    - Metric history (`features/history/`): 30/90 days, summary, caption, inline SVG charts by type with a tooltip, table view, related metrics, levels footer
    - Quick capture (`features/capture/`): one sheet for thought, link, quick log and task, drafts, the "+" buttons, N and Cmd/Ctrl+N, and the Android share target (`public/share-target.js`)
    - Today (`features/today/`): header and day dial, companion note, path with "Still open", tracker panels with per-type controls, "Log more", "Log for yesterday", the dock's quick log
  - API types generated from OpenAPI (`src/lib/api-types.ts`, used through `src/lib/types.ts`).
  - Shared helpers: local days (`lib/dates.ts`), repeat rules (`lib/recurrence.ts`, checked against `lib/recurrence.cases.json` together with the backend), consistency and levels (`lib/stats.ts`, for P1-17 too).
  - The dock slot (`app/dock.ts`): a screen can put a row above the tab bar.
- **Phase 2 so far:**
  - `backend/scripts/llm_bench.py` (P2-01).
  - Migration `0003` (P2-02): `jobs`, `chunks` (`vector(768)`), `radar_queries`, `attachments`, and the `vector` extension. Models in `app/models/jobs.py` and `app/models/ingest.py`.
  - Edges and attachments sync, with their rules in `app/services/sync.py`. The device store is Dexie version 2.
  - The job queue (`app/services/jobs.py`) and worker (`app/worker/`, `just worker`), started by `just serve` and `just dev` (P2-03).
  - The LLM layer (`app/llm/`: router with the private guard, client, prompts, structured output) and the first handler, `llm_check` (`app/worker/tasks/`). Prompts in `prompts/`, pinned by `prompts/released.json` (P2-04).
  - AI status (P2-05): `GET /api/llm/status`, `GET /api/jobs`, the worker heartbeat (`app/services/ai_status.py`), `lib/aiStatus.ts` feeding the pill and Settings' AI queue row.
  - Nodes of every type, the edges API, `GET /api/graph/local/{id}` (`app/services/graph.py`) and wikilinks (`app/services/wikilinks.py` ↔ `lib/wikilinks.ts`); keep/dismiss/link offline in `lib/links.ts` (P2-06).
  - Ingestion (P2-07): `app/ingest/` (safe fetch, links), the `ingest_node` handler, the backlog sweep, the `extracts` table, `GET /api/links/preview` and the capture sheet's live preview (`lib/linkPreview.ts`).
  - Chunks, summaries and embeddings (P2-08): `app/ingest/chunker.py`, the `chunk_node`, `summarise_node` and `embed_node` handlers, prompts `chunk_summary` and `summary_reduce`, `app/llm/embeddings.py`.

### Follow-ups and known risks

1. ~~Sync cursor gap~~: fixed (migration 0002, D-045).
2. ~~Never copy `server_seq` from a client row~~: done (D-045).
3. **Undesigned screens** (login, Track overview, setup) are composed and flagged; real designs come later (D-037).
4. **Mockups:** export them to `design/mockups/` on request, when a screen needs a visual comparison (D-037).
5. **Papyrus texture on a real phone (P1-19).** Fine with a 4× CPU throttle (D-046); confirm on the phone.
6. ~~Repeat rules on the phone~~: done (D-053). `rrule` 2.8.1 installed; both sides are tested against one fixture. If a rule is ever added to it, regenerate the dates from `occurs_on`, never by hand.
7. ~~Loader orbit colour~~, ~~router~~, ~~taste skill~~: done (D-047, D-049).
8. **Install on Android (P1-10 done-when, P1-19).** Waits for Tailscale. P1-19 also checks the real share sheet: "Share → Spark" from YouTube and Chrome in airplane mode, and the sheet above the keyboard.
9. ~~Export button~~: done (D-056).
10. **Rejected changes.** They're kept in the device's `rejected` table and counted in the pill ("2 changes need a look"), but there's no screen yet to review or retry them. Consider one with P1-19.
11. ~~Tasks can't be created in the app~~: done with quick capture's Task type (D-054). There's no way to edit or delete a task yet (task detail, below).
12. **Task detail** (tapping a task's text, SCREENS §2.3) is out of scope in SCREENS; the text isn't interactive yet.
13. **CI installs a pinned `just`.** `extractions/setup-just` failed when its GitHub release lookup came back empty, so `.github/workflows/ci.yml` downloads `just` straight from its release (`JUST_VERSION: 1.59.0` at the top). To upgrade, change that value.
14. **A failed nightly backup only shows in Settings.** If Docker isn't running at night, the files are still written and Settings shows "The database backup didn’t run: …" in the attention colour. The status pill doesn't show it; consider feeding `GET /api/export` into the pill's `problem` with P1-19 if backups matter enough to surface everywhere.
15. **Exports and the dev database.** The first real export (2026-10-23, from Settings) wrote empty files and a 43 KB dump, because the dev database holds tombstones only. Real data arrives once you start logging.
16. **Reference lists in summaries (P2-08).** A page's "References" or "External links" sections are chunked, summarised and embedded like the rest, and can colour the document summary. Consider dropping such sections before chunking (D-074).
17. **Summaries are slow:** ~41 s per chunk on this laptop, so a 400-page PDF takes ~4½ hours (D-074). P2-09 should show progress and run big PDFs last.

---

## P1-19 briefing (Phone setup, offline test, screenshot pass, audit)

Spec: PHASE_1_PLAN P1-19, ARCHITECTURE §1 (Tailscale, HTTPS), and the follow-ups above (5, 8, 10, 14). It can't start until **Tailscale** runs on the laptop and the phone. Claude asks before installing anything on the machine.

- **`docs/SETUP_PHONE.md`:** Tailscale on the phone, `tailscale serve` on the laptop (HTTPS on the tailnet only; never a public port), install the PWA, check persistent storage.
- **Offline checklist on the real phone:** logging offline, reconnect, a conflict (rename the same tracker on both devices), a tombstone, and a share-target capture in airplane mode ("Share → Spark" from YouTube and Chrome).
- **Screenshot pass** of every Phase 1 screen and state with `playwright-cli` (360×800, 1280×800, light, dark), then the **`web-design-guidelines` audit**, fixing what doesn't conflict with the design docs.
- **Also check on the phone:** the papyrus texture's scroll performance (D-046) and the capture sheet above the keyboard.
- **Done when:** the checklist passes end to end and the audit's must-fix items are resolved. Then the Phase 1 gate: 14 of 14 days logged.

## Handover notes for a new session

- **Where the last session stopped (2026-10-23):** P2-08 is in review on `p2-08-chunker` (D-074). To resume:
  1. Check that the P2-08 PR is merged (`gh pr list --state all --limit 3`).
  2. Start **P2-09** (PDFs and attachments) on `p2-09-pdfs` from an up-to-date `main`. `pymupdf` and `python-multipart` are approved (D-062). Feed pages to `chunk([(page, text), …])` for page locators. PDF links already wait as `waiting_pdf` (D-073). Big PDFs need the lowest priority and visible progress (D-066). The capture sheet's PDF type and offline file storage are UI work (screenshots).
- **Testing ingestion against real links:** use a throwaway database (`spark_e2e`, as in the export notes), an API on :8001, a worker with the same `DATABASE_URL`, and a second Vite on :5175 with `SPARK_API=http://127.0.0.1:8001`. Drop the database afterwards. `fetch.use_transport` mocks the network in tests.
- **Wikilinks (P2-06):** any change to parsing goes into both `app/services/wikilinks.py` and `frontend/src/lib/wikilinks.ts`, with a case in `frontend/src/lib/wikilinks.cases.json`. Never change `MENTIONS_NAMESPACE`.
- **Testing AI states without touching Ollama (P2-05):** run the API and worker with `OLLAMA_BASE_URL=http://127.0.0.1:11999/v1` (a dead port) and queue an `llm_check` job; restart without it to watch the job run. Delete test jobs afterwards. Use `?state=ai-paused` for screenshots.
- **Writing an LLM task (from P2-04):**
  1. Add `prompts/<task>/v1.md` and run `uv run python scripts/release_prompts.py`.
  2. Add a handler module in `app/worker/tasks/` (import it in `tasks/__init__.py`).
  3. Call `generate(ctx, prompts.load(task), variables, OutputModel, private=…)`.

  Never edit a released prompt; add `v2`. Check against the real model with a script like `scripts/llm_smoke.py`.
  3. The **Phase 1 gate** runs alongside (D-060): the owner logs on 14 of 14 days, some offline on the phone. Check it with SQL (days with a live `metric_log`; ids appear once). A bug found while logging comes before the next Phase 2 ticket.
- **Ollama and the benchmark (P2-01):**
  - Talk to Ollama on `127.0.0.1`, never `localhost`; on Windows `localhost` adds ~2 s per request (D-067).
  - The model runner shows up as `llama-server` in Task Manager, not `ollama`.
  - Rerun the benchmark with the command in `docs/evals/baseline.md`, with stderr sent to `artifacts/bench/bench.log` so the owner can watch it (`Get-Content artifactsenchench.log -Wait`).
  - Benchmark prompts must differ per run, or Ollama's prompt cache fakes the prompt speed.
- **Screenshots and tests vs. the cold-start loader:** every page load is a cold start, so Sisyphus covers the app for 8 s. Add `?loader=off` to URLs in playwright runs (or set `localStorage["spark.loaderOnOpen"] = "off"`).
- **Copying files:** create the destination and check every copy (`cmp`) before removing anything; never delete a source folder in the same command. An icon set was lost that way once and the owner had to add it back.
- **The phone's app** is `just serve` on :8000 behind `tailscale serve`. If it's not running, the phone shows "Laptop offline". `just dev` also uses :8000, so stop one before starting the other.
- **Push the PROGRESS update before the PR merges.** The handover commit after P1-17 was pushed after #19 merged and missed `main`; P1-18's branch carried it over.
- **Testing the export:** run the API against a throwaway database (create `spark_e2e`, `alembic upgrade head` with `DATABASE_URL` pointing at it, start uvicorn with `DATABASE_URL` and `EXPORT_DIR` set to a scratchpad folder), seed through the API, then restore the dump as in `docs/BACKUP.md`. Drop the throwaway databases afterwards. Never seed the dev database just to fill an export.

- **Tool paths in Claude's Bash shell.** They aren't on PATH there (the owner's VS Code terminal is fine). Prefix commands with:
  `export PATH="$PATH:/c/Users/singh/AppData/Local/Microsoft/WinGet/Links:/c/Program Files/Docker/Docker/resources/bin:/c/Users/singh/AppData/Roaming/npm"`
  That covers `just`, `docker` and `playwright-cli`.
- **Running the app:**
  - The owner sometimes leaves a Vite dev server running on :5173 from this repo. It serves the working tree, so reuse it rather than killing it (check with `Get-NetTCPConnection -LocalPort 5173`).
  - `just dev` runs the API (:8000) and Vite (:5173); Vite proxies `/api` and `/health`.
  - To restart only the API (for session tests), run `just api` and `just web` separately.
  - Run them as background tasks and stop them afterwards. A leftover uvicorn can keep port 8000 busy; find it with `Get-NetTCPConnection -LocalPort 8000`.
- **Signing a test browser in:** `POST /api/auth/login` with `SPARK_API_TOKEN` read from `.env` inside a generated script. **Never print the token**, and delete the generated script afterwards.
- **Dev-only switches:**
  - On every screen: `?state=empty|offline|ai-working|error`.
  - On Today: `?day=yesterday` (backdating).
  - Metric history: `/history/<metric id>?range=90&view=table`. For the SQL check, run `psql` inside `spark-db` and bucket days with `ts AT TIME ZONE '<browser tz>'`.
  - Testing the share target needs the service worker, so use a production build: `pnpm build`, then `pnpm exec vite preview --port 4173` (it proxies `/api` like dev), and post a multipart form to `/share-target`.
  - `?loader=show|still` forces the loader.
  - On `/styleguide`: `?sheet=open`, `?toast=show`, `?texture=off` and `?probe=paper`.
  - `window.spark` exposes `{ repo, sync, db }` in dev, for offline tests (e.g. `window.spark.repo.create("events", …)`).
- **Offline tests:** use playwright-cli's `run-code` with `page.context().setOffline(true|false)`. Locators: prefer `getByRole(..., { exact: true })`, because labels like "Choice 1" also match "Remove choice 1". `run-code` can't `import` Node modules, so inline any data.
- **Screenshots** go in `artifacts/screens/<ticket>/` (gitignored). Full-page shots draw fixed elements (the tab bar) mid-page; that's a screenshot quirk, not a bug.
- **Test data hygiene:** backend tests use a separate `spark_test` database, recreated on each run, and frontend tests use `fake-indexeddb`. Manual tests write to the owner's **dev** database, so tombstone anything created (`window.spark.repo.remove` + `syncNow`). Right now the dev database holds no live areas, trackers, metrics, tasks, nodes or events; tombstones only (checked after P1-17).
- **After changing the API,** run `just api-types` and commit `src/lib/api-types.ts`.
- **Shell quirks on this machine:**
  - Bash sometimes fails to parse long commands with several heredocs and mixed quotes. Use the Write tool for files, or one heredoc per command.
  - Python printing non-ASCII to the console needs `PYTHONIOENCODING=utf-8`.
  - Files written by Python in text mode get CRLF line endings on Windows. Write with `newline="\n"`, or run `sed -i 's/\r$//'` on changed files before committing. Watch for `\n` inside Python strings meant for TypeScript regexes; use raw strings.
  - Long-running waits: don't chain `sleep`s. Use a background command with an `until …; do sleep 15; done` loop (e.g. waiting for CI).
  - Sources downloaded for checking (e.g. quotes) go in the scratchpad and are only searched as data.

---

## Phase 2 — Second brain, journal and research radar

Plan: `docs/PHASE_2_PLAN.md` (agreed 2026-10-23; 25 tickets). Built while the Phase 1 gate runs (D-060). The laptop is CPU only (i5-1340P, 16 GB, no NVIDIA GPU). Ollama 0.40.8 has `qwen3.5:4b` (default), `gemma4:e4b`, `llama3.1:8b`, `nomic-embed-text` (default embedder, 768) and `qwen3-embedding:0.6b` (D-067).

**Settled before P2-01:**
- **Models (D-061):** candidates `qwen3:4b`, `gemma3:4b`, `nomic-embed-text`, `qwen3-embedding:0.6b` (~6.7 GB), plus `llama3.1:8b` as the reference.
- **Dependencies (D-062):** each is added by its ticket.
- **Queue (D-063):** our own Postgres queue.
- **Worker (D-064):** its own process, started by `just serve` and `just dev`.
- **Graph (D-065):** Sigma.js.
- **Design defaults (D-066):** all confirmed.

| # | Ticket | Track | Status | PR | Notes |
| --- | --- | --- | --- | --- | --- |
| — | Phase 2 plan and decisions | — | ✅ | #25 | D-060 to D-066 |
| P2-01 | Model baseline and embedding choice | L | ✅ | #26 | D-067; Ollama 0.40.8; `qwen3.5:4b` + `nomic-embed-text` (768); results in `docs/evals/baseline.md` |
| P2-02 | Phase 2 schema: jobs, chunks, radar queries, attachments | B | ✅ | #27 | D-068; migration `0003` (pgvector); edges and attachments sync; Dexie v2 resets the pull cursor once |
| P2-03 | Job queue and worker | L | ✅ | #28 | D-069; claim token (id, attempts), leases, advisory LLM lock, retries; `just serve` and `just dev` start the worker |
| P2-04 | LLM layer: client, router, prompts, structured output | L | ✅ | #29 | D-070; private guard tested; thinking off locally; `llm_check` ran on the real Ollama |
| P2-05 | AI status in the app | F | ✅ | #30 | D-071; worker heartbeat; only runnable work counts; pill "Synced · AI paused"; `?state=ai-paused`; 37 screenshots |
| P2-06 | Nodes and edges API, edge sync, wikilinks | B | ✅ | #31 | D-072; mentions derived on laptop and device with UUIDv5 ids; local graph with caps; `lib/links.ts` keep/dismiss offline |
| P2-07 | Ingestion: links and text | L | ✅ | #32 | D-073; `extracts` table (migration 0004); safe fetching; backlog sweep; `processed` fix; live link preview in the capture sheet |
| P2-08 | Chunker, summaries, embeddings | L | 🔄 | #33 | D-074; pure chunker with invariant tests; resumable map-reduce (migration 0005); embeddings with nomic prefixes |
| P2-09 | PDFs and attachments | B | ⏳ | | |
| P2-10 | Hybrid search and chat with notes | L | ⏳ | | |
| P2-11 | Suggested links | L | ⏳ | | |
| P2-12 | Research form for ideas | L | ⏳ | | |
| P2-13 | Research radar | L | ⏳ | | |
| P2-14 | Note / idea page and editor | S | ⏳ | | |
| P2-15 | Brain graph | S | ⏳ | | |
| P2-16 | Research matches feed | S | ⏳ | | |
| P2-17 | Journal: list and editor | S | ⏳ | | |
| P2-18 | Journal import | L | ⏳ | | |
| P2-19 | Think with me | S | ⏳ | | |
| P2-20 | Distill to brain | S | ⏳ | | |
| P2-21 | Quick-log mapping and capture suggestions | S | ⏳ | | |
| P2-22 | Tracker sketch | S | ⏳ | | |
| P2-23 | Today's companion note | S | ⏳ | | |
| P2-24 | Model evals per task | L | ⏳ | | |
| P2-25 | Phone pass, screenshot pass, audit | — | ⏳ | | |

**Phase 2 gate:** 50+ notes in the brain (including imported journal entries), at least one research match found useful, more suggested links kept than dismissed; and the Phase 1 gate passed first (D-060).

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
| D-053 | Today: built from the device, shared repeat-rule fixture, one log per metric per day, Undo per edit, backdating proposal, consistency and levels |
| D-054 | Quick capture: one sheet, Phase 1 types, drafts, openers and shortcuts, share target via the service worker, keyboard-aware sheet |
| D-055 | Metric history: route, on-device computation, summary and caption rules, SVG charts, one XP rule, levels footer |
| D-056 | Export and backup: `pg_dump` in the container, first chance after 03:00, staged files, failed backup reported not raised |
| D-057 | Phone setup: Tailscale URL, `just serve` as one process, screenshot pass, audit fixes and open questions |
| D-058 | Sisyphus on every cold start (first frame in `index.html`, Settings switch); new app icon "A · Literal" |
| D-059 | The cold-start loader holds 8 s, not 4 |
| D-060 | Phase 2 runs alongside the Phase 1 gate |
| D-061 | Phase 2 model candidates (two 4B instruction models, two embedders) |
| D-062 | Phase 2 dependencies |
| D-063 | Our own Postgres job queue (`run_after`, `dedupe_key`, `lease_until`) |
| D-064 | The worker is its own process, started with `just serve` / `just dev` |
| D-065 | The Brain graph renders with Sigma.js |
| D-066 | Phase 2 design defaults confirmed |
| D-067 | Default models `qwen3.5:4b` and `nomic-embed-text` (768); Ollama 0.40.8 |
| D-068 | Phase 2 schema as built: migration `0003`, edges and attachments sync, Dexie v2 |
| D-069 | Job queue and worker as built: claim token, leases, advisory LLM lock, retries, jobs after sync |
| D-070 | LLM layer as built: private guard, routes, thinking off locally, job-level retry, prompt format and pinning |
| D-071 | AI status: worker heartbeat, only runnable work counts, "Synced · AI paused", "AI is off on the laptop" |
| D-072 | Nodes, edges, local graph; wikilinks derived on laptop and device with the same ids |
| D-073 | Ingestion and link previews: `extracts`, safe fetching, backlog sweep, `processed` fix |
| D-074 | Chunker, map-reduce summaries kept per chunk, embeddings with model prefixes |
