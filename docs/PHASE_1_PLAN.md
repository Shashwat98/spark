# Phase 1 Plan — Core, tracker and design foundation

Goal: a tracker I use every day, on laptop and phone, that works offline, needs no LLM, and already looks and feels like the final app (Direction D · Small Planet).

Work through tickets **in dependency order**, one per Claude Code session where possible. Each ticket lists what "done" means. Tick the box when its acceptance criteria pass, tests are green and (for UI tickets) screenshots have been checked.

**UI sources of truth:** `SCREENS.md` and `design-system.md` > `DESIGN.md` > mockups > guessing (never; ask). Open questions marked **Phase 1** in `docs/DESIGN_REVIEW.md` must be answered before the ticket that needs them.

---

## Build order

Backend (B) and frontend foundation (F) tracks can run in parallel; screens (S) need both.

| # | Ticket | Track | Needs |
| --- | --- | --- | --- |
| P1-01 | Monorepo skeleton and tooling | — | — |
| P1-02 | Database, migrations, syncable mixin | B | 01 |
| P1-03 | Single-user auth | B | 02 |
| P1-04 | Tracking structure API | B | 03 |
| P1-05 | Events API | B | 04 |
| P1-06 | Tasks API | B | 03 |
| P1-07 | Nodes API (unprocessed captures) | B | 03 |
| P1-08 | Sync endpoints | B | 04, 05, 06, 07 |
| P1-09 | Design tokens, fonts, papyrus texture | F | 01 |
| P1-10 | App shell, primitives, connection states | F | 09 |
| P1-11 | Sisyphus loader and quotes | F | 10 |
| P1-12 | Offline store and sync engine | F | 08, 10 |
| P1-13 | Login and Settings (minimal) | S | 03, 10 |
| P1-14 | Tracker builder and Track overview | S | 12 |
| P1-15 | Today | S | 12, 14 |
| P1-16 | Quick capture sheet | S | 12, 15 |
| P1-17 | Metric history | S | 12, 14 |
| P1-18 | Export and backup | B | 05, 06, 07 |
| P1-19 | Phone setup, offline test, screenshot pass, audit | — | all |

---

### P1-01 · Monorepo skeleton and tooling
- [x] `backend/` with uv, FastAPI, SQLAlchemy 2 (async, asyncpg), Alembic, pydantic-settings, ruff, mypy, pytest
- [x] `frontend/` with pnpm, Vite, React, TypeScript, **Tailwind v4**, ESLint, Vitest, vite-plugin-pwa. Keep the existing `frontend/src/assets/sisyphus/` folder intact.
- [x] `GET /health` returns `{status: "ok", db: "ok"|"down"}`
- [x] Root `justfile` with `dev`, `test`, `lint`, `migrate` (replaces the Makefile; D-024)
- [x] GitHub Actions: backend lint + tests, frontend lint + tests

**Done when:** `just dev` starts API and Vite; `just test` passes locally and in CI.

### P1-02 · Database, migrations, syncable mixin
- [x] `docker compose up -d db`; `.env` wired via pydantic-settings
- [x] Syncable mixin: `id` (client UUID), `created_at`, `updated_at`, `deleted_at`, `server_seq`, `origin_device`
- [x] Global sequence for `server_seq`, set on every insert/update (trigger)
- [x] Migration: `areas`, `trackers`, `metrics`, `events`, `tasks`, `nodes`, `edges`, `sync_conflicts`, `settings` per `DATA_MODEL.md`. Seed `settings.display_name = "Shash"`.

**Done when:** migrations apply on an empty DB and downgrade cleanly; a test proves `server_seq` increases on insert and update.

### P1-03 · Single-user auth
- [x] `SPARK_API_TOKEN` in `.env`; `POST /api/auth/login` sets an HTTP-only, Secure, SameSite=Strict session cookie
- [x] All API routes live under `/api` (D-038); all routes except `/health` and `/api/auth/login` require the session or `Authorization: Bearer`

**Done when:** unauthenticated requests get 401.

### P1-04 · Tracking structure API
- [x] CRUD for areas and trackers; PATCH-only for metrics (no DELETE route)
- [x] Metric `type` immutable: PATCH that changes type → 409 with a hint to version
- [x] `POST /metrics/{id}/new-version` archives the old metric, creates a new one with `supersedes` + `version + 1`
- [x] Per-type validation of `options`/`target` (D-027); **scale is fixed at 1–5** with optional labels (D-021)
- [x] Tracker `cadence` (`daily | weekly | days | whenever`) with `cadence_days` validated per cadence (D-025). No pin flag: Today picks trackers by cadence (D-026)

**Done when:** tests cover create, rename, archive, version chain, type-change rejection and cadence validation.

### P1-05 · Events API
- [x] `POST /events` validates values against the metric's type (boolean 0/1, scale 1–5, duration in seconds, choice in options)
- [x] `kind='quick_log'` accepts raw text with no metric
- [x] `GET /events?metric_id&from&to` and `GET /events?kind=quick_log`

**Done when:** invalid values are rejected with clear messages; backdated logs work.

### P1-06 · Tasks API
- [x] CRUD; optional `area_id`, `due_date` (one-off), `starts_on` + `rrule` (recurring; validated with `dateutil.rrule`; D-029)
- [x] `POST /tasks/{id}/complete` writes a `task_done` event (with `occurrence_date` for recurring tasks)
- [x] `GET /tasks/today?date=` returns today's tasks plus **"Still open"**: earlier unfinished one-off tasks. Recurring tasks never carry over (D-029).

**Done when:** a Mon/Wed/Fri task appears on those days only; completing one occurrence doesn't complete the others; an undone one-off task from Monday shows under "Still open" on Wednesday.

### P1-07 · Nodes API (unprocessed captures)
- [x] CRUD for nodes of type `note`, `idea`, `source` (link) with `metadata.processed = false` (D-022)
- [x] URL captures store the URL and any shared title/text; no fetching yet

**Done when:** a thought and a link can be created, edited and tombstoned; nothing tries to process them.

### P1-08 · Sync endpoints
- [x] `POST /sync/push`: batch upsert, LWW on `updated_at`, losers logged to `sync_conflicts`, tombstones honoured, idempotent
- [x] `GET /sync/pull?cursor=`: rows from all syncable tables with `server_seq > cursor`, paged, new cursor returned
- [x] Future-timestamp clamp (> 24 h ahead) with a log entry

**Done when:** tests prove: duplicate push is a no-op; older edit loses and is logged; tombstone propagates; pull pages are complete and ordered.

### P1-09 · Design tokens, fonts, papyrus texture
- [x] Fix the loader path in `design-system.md` (`sisyphus/` → `frontend/src/assets/sisyphus/`; done in the docs pass, D-037)
- [x] CSS variables (light + dark) and the Tailwind v4 theme exactly as in `design-system.md`; no colours outside the tokens; no red, green or orange anywhere
- [x] Self-hosted Fraunces and Commissioner (woff2, subset to the needed weights and axes, `font-display: swap`), precached by the service worker
- [x] Papyrus texture per `design-system.md`, mounted once as a fixed layer (or pre-rendered per-theme WebP tiles). Measure scroll performance on a mid-range Android phone and pick the cheaper option if it drops frames
- [x] Contrast check of `ink-muted` and `line-strong` on the textured paper in both themes (≥ 4.5:1 text, ≥ 3:1 controls); adjust and record any change in `design-system.md`
- [x] A dev-only `/styleguide` route showing tokens, type scale and primitives (primitives are added as P1-10 builds them)

**Done when:** `/styleguide` matches `design-system.md` in screenshots at 360×800 and 1280×800, light and dark, and the contrast numbers are written down.

### P1-10 · App shell, primitives, connection states
- [x] PWA manifest: name, icons, `display: standalone`, `background_color` = the loader's paper colour, share target declared (handled in P1-16)
- [x] Service worker precaches the shell and fonts; the app opens offline after first visit
- [x] Shell and navigation per `SCREENS.md` §0; the Brain and Journal tabs, and Goals and Review under More, show a calm "Coming in a later phase" state built from the design system
- [x] Core primitives per `design-system.md` component anatomy (buttons, chips with `line-strong`, panels, sheets, list rows, moon-phase scale input, Undo toast that stays 5 s; D-036)
- [x] Connection status per `SCREENS.md` §0: synced · syncing N… · laptop offline (capture works; AI actions greyed with "Needs the laptop") · AI working (non-blocking). Phase 1 never shows "AI working" for real, but the component exists
- [x] Dev state switch `?state=empty|offline|ai-working|error` on every screen (`error` = a rare system problem in the status pill, D-036)
- [x] `navigator.storage.persist()` requested on first launch

**Done when:** installed on Android from the Tailscale URL, the shell opens in airplane mode, and every primitive and connection state has a screenshot.
_(P1-10: the offline start and every screenshot are done; the Android install itself waits for Tailscale and is checked again in P1-19.)_

### P1-11 · Sisyphus loader and quotes
- [x] Treadmill loop per `frontend/src/assets/sisyphus/README.md`: figure fixed mid-slope, planet and shrubs rotating right to left, boulder's paper fill hiding shrubs, legs interpolated between the key frames in JS with `requestAnimationFrame`, planted foot at exactly ground speed (D-017)
- [x] Don't create `tools/make_frames.py`; the key frames are final (D-037)
- [x] Show rules: only if not ready within ~400 ms; once shown, at least ~2.5 s; tap to skip; static frame under `prefers-reduced-motion` (D-035)
- [x] `src/content/quotes.json`: 10–15 verified quotes following `docs/DESIGN_WORKFLOW.md` (traceable, public-domain translations, no known misattributions); never any of the last 3 quotes (D-035)

**Done when:** a screen recording shows no foot-skate; the reduced-motion version is static; quote sources are listed in the file.

### P1-12 · Offline store and sync engine
- [x] Dexie schema mirroring syncable tables + `outbox` + `meta`
- [x] All writes go through a repository layer: write row + outbox entry in one transaction; UUIDv7 ids
- [x] Sync loop: push → pull, on open / online / every 60 s / manual; exponential backoff when unreachable
- [x] Feeds the connection status component (pending count)

**Done when:** Vitest covers outbox, cursor handling and client-side LWW; manual test: log 10 things in airplane mode, reconnect, all 10 appear on the laptop exactly once.

### P1-13 · Login and Settings (minimal)
- [x] Login: one token field, composed from design-system components (not separately designed; screenshot for review)
- [x] Settings per `SCREENS.md` (Phase 1 subset): sync status and pending items, storage persistence status, theme (System / Light / Dark, stored on the device), per-area gamification toggle, display name (editable only while the laptop is reachable; D-030), "Export everything" (runs the laptop export; "Needs the laptop" offline; D-031)

**Done when:** the session survives restarts; Settings screenshots reviewed.

### P1-14 · Tracker builder and Track overview
- [x] Tracker builder per `SCREENS.md`: first-run empty state; create/edit/reorder/archive areas, trackers, metrics; per-type metric editor; "Change type" explains versioning in one sentence
- [x] "Spark's sketch" (LLM proposal) is Phase 2: hide it, or show it greyed with "Needs the laptop" per SCREENS.md
- [x] Offer the starter check-in tracker on first run
- [x] Track overview (list of areas → trackers): not separately designed; compose from the design system and screenshot for review
- [x] Cadence picker: daily, weekly (one weekday), chosen days, whenever (D-025)

**Done when:** I can build my real structure on the phone, offline.

### P1-15 · Today
- [x] Per `SCREENS.md`: greeting with display name, day dial, tasks with "Still open", tracker panels (trackers due today in builder order, first 6 as panels, the rest and `whenever` trackers under "Log more"; D-026), quick-log field
- [x] Companion note: canned non-numeric lines from SCREENS §2.2, plus "Welcome back" after 3+ days away (D-034)
- [x] Day dial: ring and the "now" marker only; no sleep or duration arcs yet (D-033)
- [x] Undo instead of confirm on every completion and log
- [x] Backdating ("log for yesterday")

**Done when:** a full day's logging takes under a minute in total; screenshots match the mockups in every state.
_(P1-15: a full day is 13 taps (7 logs, 2 tasks, a quick log; D-053). Screenshots at 360×800 and 1280×800, light and dark, in every dev state. Backdating is a proposal, flagged in `DESIGN_REVIEW.md`.)_

### P1-16 · Quick capture sheet
- [x] Per `SCREENS.md`, Phase 1 types: thought, link, quick log, task. PDF shows "Coming in a later phase" (D-022)
- [x] Thought has an Idea / Note toggle (default Idea); the "links to ideas/topics" field is hidden until Phase 2 (D-032). A quick log attached to a tracker stores `payload.tracker_id` (D-028)
- [x] Opens from every screen; desktop Cmd/Ctrl+N with plain "N" fallback, never while focus is in a text field, the editor or the quick-log box (D-036)
- [x] Android share target pre-fills a link or text capture; works offline (stored via the outbox)
- [x] Drafts per `SCREENS.md`

**Done when:** sharing a link from YouTube or Chrome on the phone in airplane mode lands as an unprocessed node on the laptop after reconnect.
_(P1-16: proven in Chrome against the production build. The share was posted to `/share-target` offline, the service worker kept it, it was saved from the pre-filled sheet, and after reconnecting it was on the laptop once as `source`, `kind: video`, `processed: false` (D-054). The same check on the phone itself waits for Tailscale (P1-19).)_

### P1-17 · Metric history
- [x] Per `SCREENS.md`: 30/90-day views, gaps instead of interpolation, table view, moon phases for scales
- [x] "Days this week" and "best run", never a reset counter
- [x] XP per area (understated): +10 per log, +20 per task; level = floor(sqrt(XP / 100)); hidden when the area's gamification is off

**Done when:** numbers match a hand-checked SQL query for one metric.
_(P1-17: checked on a seeded "Hours" metric (90 days, with gaps). Postgres, bucketing days in the browser's time zone, gave 24 of 30 and 71 of 90 days logged, 5 of the last 7, a best run of 25 (gaps and islands), a middle half of 7 to 8 h (`percentile_cont`), and 3510 XP = level 5. The screen showed the same (D-055).)_

### P1-18 · Export and backup
- [x] `POST /export` and a nightly job (APScheduler in the API process)
- [x] Markdown per node and task, CSV per metric, JSON tracker structure, `pg_dump`, all to `EXPORT_DIR`

**Done when:** a fresh DB restores from the dump and the CSVs open cleanly.
_(P1-18: a scheduled export of a seeded database (147 logs, tasks, captures) was restored with `pg_restore` into a fresh database: every table's rows hashed identical, with the same `server_seq` and migration head, and the restored triggers kept working. Every CSV parsed with a UTF-8 BOM and a constant column count. A test repeats the restore whenever `spark-db` is up. Restore steps: `docs/BACKUP.md` (D-056).)_

### P1-19 · Phone setup, offline test, screenshot pass, audit
- [x] `docs/SETUP_PHONE.md`: Tailscale on the phone, `tailscale serve` on the laptop, install the PWA, verify persistent storage
- [x] Offline checklist: logging offline, reconnect, conflict (edit the same tracker name on both devices), tombstone, share-target capture offline
- [x] `playwright-cli` screenshot pass of every Phase 1 screen and state (360×800, 1280×800, light, dark)
- [x] `web-design-guidelines` audit of Phase 1 screens; fix what doesn't conflict with the design docs

**Done when:** the checklist passes end to end and the audit's must-fix items are resolved.
_(P1-19: installed on the OnePlus Nord 4 from https://spark.tail0f1784.ts.net. Checked in the laptop's database: 19 entries from the phone, each exactly once, no duplicate ids; a YouTube share as one unprocessed `video` link; an Undo as a tombstone; and the conflict (the same tracker renamed offline on the phone and then on the laptop) kept the newer laptop name on both devices and logged the phone's in `sync_conflicts`. The owner ran the rest of the checklist on the phone and reported it good. Audit must-fix items fixed (D-057).)_

---

## Phase 1 gate

Logged on 14 of 14 days, some of it offline on the phone, with no lost or duplicated entries. Then write `PHASE_2_PLAN.md`.
