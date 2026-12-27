# Decision Log

Short records of decisions and why. Add a new entry rather than editing an old one; mark superseded entries.

Format: **D-NNN — Title** · date · status (accepted / superseded by D-xxx)

---

**D-001 — One shared data core instead of pairwise module integrations** · 2026-10-20 · accepted
Five modules integrated pairwise would mean ten integrations. All modules read and write the same tables (nodes, edges, events, tracking tables), so "feeds into each other" is a property of the data, not code.

**D-002 — Fully local LLM via Ollama; slow is acceptable** · 2026-10-20 · accepted
Privacy and cost. All LLM work is queued, so latency mostly doesn't matter. Every task routes through one OpenAI-compatible client so any task can move to an API by config. Private content is hard-blocked from external routes.

**D-003 — Laptop is the server; phone is offline-first** · 2026-10-20 · accepted
No always-on host. The phone keeps an outbox and read cache and syncs when the laptop is reachable. LLM features are unavailable while it isn't. Revisit if the laptop is off most of the times I want to sync (then move app + DB to an always-on box; the sync design doesn't change).

**D-004 — Built from scratch, not on Obsidian** · 2026-10-20 · accepted
The cross-module joins (goal ↔ tasks ↔ notes ↔ journal ↔ reviews) need one data model. Existing journal entries are imported in Phase 2.

**D-005 — Tracking is user-defined; the app fixes only value types** · 2026-10-20 · accepted
Areas, trackers and KPIs are created by me. Types (boolean, number, scale, duration, choice, text) are fixed because patterns need typed values. Metrics are never hard-deleted or retyped in place; type changes create a new version.

**D-006 — Companion tone, not a strict coach** · 2026-10-20 · accepted
No punitive mechanics, no streak resets, no decimal precision in the UI. Still honest: patterns are named kindly, and computed from data rather than invented.

**D-007 — "Knows the world" requires retrieval** · 2026-10-20 · accepted
A small local model knows far less than frontier models and invents facts confidently. World-knowledge answers search first (self-hosted SearXNG) and cite sources.

**D-008 — Primary linking goal is idea ↔ active research** · 2026-10-20 · accepted
My brainstorms on space, physics and technology should connect to current papers. Missing small everyday links is acceptable. Implies a research radar (arXiv, Semantic Scholar) and an LLM-written "research form" of each idea to bridge casual language and paper jargon.

**D-009 — PWA first; Capacitor wrap only if needed** · 2026-10-20 · accepted
One codebase covers web and Android, offline mode and the share target. Wrap only if storage eviction, widgets or a quick-capture tile become real problems.

**D-010 — Postgres + pgvector, no graph database** · 2026-10-20 · accepted
Personal scale (< 50k nodes) is well within recursive CTEs over an edges table. One datastore to run and back up.

**D-011 — Row-level last-write-wins for sync (Phase 1)** · 2026-10-20 · accepted
The design doc mentions per-field LWW. Row-level is simpler and enough for one user, because almost everything created offline is a new append-only row. All conflicts are logged; move to per-field if they show up in practice.

**D-012 — Tasks get their own table; companion memory gets its own table** · 2026-10-20 · accepted
Refinement of the design doc: due dates and recurrence query cleanly as columns, and companion facts need a confirm/retire lifecycle. Both still link into the graph via goal/area/node references.

**D-013 — Suggestions instead of an approval inbox** · 2026-10-20 · accepted
Suggested links show as dashed edges with a reason; keep or dismiss in one tap; untouched ones fade after 30 days. Keep/dismiss rates per prompt version and model are the quality metric.

---

## Design decisions (from the Claude Design handoff, 2026-10-20)

**D-014 — Visual direction: D · Small Planet, on papyrus** · 2026-10-20 · accepted
Chosen from six explored directions. Warm aged papyrus background with real texture (crossed fibres + age mottling from SVG noise), sepia ink text, Egyptian blue as the single companion accent. Fonts: Fraunces (voice: greeting, quotes, companion italic, numbers, journal) + Commissioner (all UI), both self-hosted for offline. Source of truth: `DESIGN.md`, `design-system.md`, `SCREENS.md`.

**D-015 — Document precedence for UI** · 2026-10-20 · accepted
`SCREENS.md` and `design-system.md` > `DESIGN.md` > Claude Design mockups > guessing (never; ask). Where mockups and specs differ (for example hairline chip borders vs `line-strong`), the specs win.

**D-016 — Accent and colour rules** · 2026-10-20 · accepted
Blue is used only for the companion (its words, suggestions, dashed suggested links, the "now" marker) and the focus ring. No red anywhere; no green or orange status colours. Control borders use `line-strong` (≥ 3:1).

**D-017 — The loader is a treadmill** · 2026-10-20 · accepted · supersedes the loop described in the original design brief
Sisyphus stays fixed mid-slope, walking and pushing, while the small planet and its shrubs turn beneath him; he never arrives. The planted foot moves at exactly ground speed (no foot-skate). The one exception: finishing a goal shows a still drawing of the boulder on the summit. Leg keyframes are interpolated in JS (`requestAnimationFrame`), not CSS path animation, because Safari is unreliable with the latter.

**D-018 — No-guilt interaction rules** · 2026-10-20 · accepted
No streak resets, no "missed" or "overdue". Counts read like "3 days this week · best run 12". Earlier unfinished tasks appear on Today under "Still open". Undo instead of confirmation dialogs (tombstones make undo cheap).

**D-019 — Confirmed UI choices** · 2026-10-20 · accepted
Greeting uses the name "Shash" (stored as a `display_name` setting). The Brain graph opens on the newest idea. Desktop capture shortcut is Cmd/Ctrl+N with plain "N" as the fallback when the browser reserves Cmd/Ctrl+N. The 1–5 scale is drawn as moon phases.

**D-020 — Build order follows roadmap phases, not design priorities** · 2026-10-20 · accepted
The design's priority tiers describe what was designed first, not what is built first. Phase 1 builds Today, quick capture (thought, link, quick log, task), tracker builder, metric history and the loader; the Brain graph waits for Phase 2.

**D-021 — Scale metrics are fixed at 1–5** · 2026-10-20 · accepted · refines D-005
Required by the moon-phase drawing and consistent with the product spec. Other ranges use the number type.

**D-022 — Phase 1 captures ideas and links as unprocessed nodes** · 2026-10-20 · accepted
So nothing captured during Phase 1 is lost. Chunking, embedding and linking run on them once Phase 2 exists. PDF capture waits for Phase 2 file storage.

**D-023 — "Do this when the laptop is back" actions are synced events** · 2026-10-20 · accepted
For example a queued Distill is an event (`distill_requested`) that syncs like any other row; the server enqueues the job on arrival. The job queue itself stays server-only.

---

**D-024 — `just` as the task runner instead of `make`** · 2026-10-22 · accepted
The dev machine is Windows, where `make` isn't available by default. `just` is one small binary (`winget install Casey.Just`), runs recipes in PowerShell on Windows and in bash on CI, so the same commands (`just dev`, `just test`, `just lint`, `just migrate`) work in both places. Recipes keep to one command per line so they behave the same in both shells.

---

## Phase 1 decisions (answers to the open questions, 2026-10-22)

**D-025 — Tracker cadence: daily, weekly, chosen days or whenever** · 2026-10-22 · accepted
`trackers.cadence` is `daily | weekly | days | whenever`, with `cadence_days` (ISO weekdays 1–7): one day for `weekly`, the chosen days for `days`, null otherwise. Covers both the product spec ("whenever") and SCREENS ("weekly on a chosen weekday, or chosen days").

**D-026 — Today shows the trackers due today; no pin flag** · 2026-10-22 · accepted · resolves DESIGN_REVIEW A ("Max 6 tracker panels")
Today shows trackers due today (daily, weekly on its day, chosen days on those days) in the builder's order. The first 6 are panels; the rest, and all `whenever` trackers, sit behind "Log more". The `pinned_to_today` flag is dropped.

**D-027 — Per-type metric settings live in `metrics.options`** · 2026-10-22 · accepted
number `{step}`, duration `{quick_minutes}`, scale `{labels}`, choice `{choices}` (2–6). Validated by Pydantic per type; no extra columns.

**D-028 — A quick log attached to a tracker stores `payload.tracker_id`** · 2026-10-22 · accepted
No schema change. Phase 2 mapping uses it as a hint.

**D-029 — Recurring tasks: `starts_on` column; only one-off tasks carry into "Still open"** · 2026-10-22 · accepted · resolves DESIGN_REVIEW C10
`tasks.starts_on` is the first occurrence (the rrule's DTSTART). A recurring occurrence that wasn't done simply isn't shown again; the task appears on its next day.

**D-030 — Settings storage** · 2026-10-22 · accepted
`display_name` (default "Shash") stays a server setting, editable in Settings only while the laptop is reachable ("Needs the laptop" otherwise). Theme (System / Light / Dark) and other display preferences are per device and stored locally. Phase 1 Settings includes the theme control; "Always dark in Journal" waits for the journal (Phase 2).

**D-031 — Phase 1 export is the laptop export** · 2026-10-22 · accepted
Settings' "Export everything" triggers `POST /export` (markdown, CSV, JSON and `pg_dump` to `EXPORT_DIR`). Offline it shows "Needs the laptop". An on-device export from local data is deferred.

**D-032 — Thought capture: Idea/Note toggle; no linking in Phase 1** · 2026-10-22 · accepted
The Thought type has an Idea / Note toggle, default Idea. The "links to ideas/topics" field is hidden until Phase 2 (no edges API in Phase 1).

**D-033 — Day dial in Phase 1: ring and "now" only** · 2026-10-22 · accepted
The sleep arc and duration arcs need a sleep metric and start times that don't exist yet; they come later.

**D-034 — Today's companion note in Phase 1: canned lines** · 2026-10-22 · accepted · resolves DESIGN_REVIEW C3
The canned, non-numeric local set from SCREENS §2.2, plus the "Welcome back" line after 3+ days away. No stat templates; the LLM writes the note from Phase 2.

**D-035 — Loader timing and quotes** · 2026-10-22 · accepted · cold-start timing superseded by D-058
Appears only after ~400 ms of waiting; once shown it holds ~2.5 s so it doesn't flash; tap skips. Quotes never repeat any of the last 3 and use the schema in `DESIGN_WORKFLOW.md` (`author`, `work`, `locator`, `translator`, `edition`, `verified`).

**D-036 — Small UI rules** · 2026-10-22 · accepted · resolves DESIGN_REVIEW C9
- Toasts stay 5 s, matching the Undo window.
- Reduced motion: loops stop on a still frame; transitions become opacity fades of at most 120 ms.
- Connection states are four: Synced, Syncing N…, Laptop offline, AI working.
- The `?state=error` dev state shows a rare system problem in the status pill in `--attention` (e.g. "Sync paused · 2 changes need a look"); nothing else on the screen changes.
- "Coming in a later phase" placeholders: the Brain and Journal tabs, and Goals and Review under More.
- Plain "N" opens capture only when focus isn't in a text field, the editor or the quick-log box.

**D-037 — Repo and design housekeeping** · 2026-10-22 · accepted
- Loader files live in `frontend/src/assets/sisyphus/`; docs point there.
- The duplicate copies of `ARCHITECTURE`, `DECISIONS`, `DESIGN_BRIEF`, `PRODUCT` and `ROADMAP` in the repo root are removed; `docs/` is the only copy.
- The four key frames are final; `tools/make_frames.py` is not recreated.
- Undesigned screens (login, Track overview, setup) are composed from existing components now and designed properly later.
- Mockups are exported to `design/mockups/` on request when a screen needs a visual comparison.
- Dependencies approved beyond the original stack: python-dateutil, APScheduler, `@fontsource-variable/fraunces`, `@fontsource-variable/commissioner`, openapi-typescript, uuidv7.

**D-038 — REST endpoints live under `/api`** · 2026-10-22 · accepted
In production FastAPI serves both the PWA and the API, so app routes like `/tasks` would collide with API routes. Every REST endpoint is under `/api/*` (e.g. `/api/auth/login`, `/api/sync/push`). `GET /health` stays at the root, and so does the PWA share-target action (`/share-target`), which the service worker handles. In dev, Vite proxies `/api` and `/health` to the API.

**D-039 — Single-user auth: stateless signed session cookie** · 2026-10-22 · accepted
- `POST /api/auth/login` exchanges `SPARK_API_TOKEN` for a cookie (`spark_session`; HTTP-only, Secure, SameSite=Strict, path `/`). Every other route except `/health` needs that cookie or `Authorization: Bearer <token>`.
- The cookie holds its issue time plus an HMAC keyed from the token, so there's no session table, sessions survive API restarts, and rotating the token signs every device out.
- Lifetime 400 days (Chrome's cap), so the phone stays signed in; logging in again renews it.
- The token must be at least 32 characters. The API refuses to start without one; alembic and scripts don't need it.
- Interactive API docs (`/docs`, `/openapi.json`) exist only when `APP_ENV=dev`.

**D-040 — Tracking API details** · 2026-10-22 · accepted
Settled while building P1-04, following SCREENS §7.3:
- Units only on number metrics; durations are always stored in seconds.
- Targets only on number and duration metrics: `{value > 0, per: day|week, direction: at_least|at_most}`, with the value in the metric's stored unit.
- Scale labels only for the ends (`"1"` and `"5"`); choices are 2–6 and must differ ignoring case.
- `DELETE` on areas and trackers is a tombstone of that row only. It doesn't cascade; the app archives trackers rather than deleting them (SCREENS §7.4).
- A metric can be versioned once. Its successor carries the tracker and sort order; the name defaults to the old one. `GET /api/metrics/{id}/versions` returns the whole chain, oldest first.
- A create with an id that already exists returns 409. Timestamps default to now when the client leaves them out.
- Validation lives in `app/services/tracking_rules.py` so sync (P1-08) applies exactly the same rules.

**D-041 — Events API rules** · 2026-10-22 · accepted
Settled while building P1-05:
- Phase 1 accepts `metric_log` and `quick_log` events; task events arrive with the tasks API (P1-06), the other kinds in later phases.
- Values follow the metric's type: boolean 0 or 1, scale a whole number 1–5, duration seconds ≥ 0, number any finite value (negatives allowed), choice one of the metric's choices exactly, text non-empty. Text is trimmed and capped at 5000 characters.
- Archived metrics still take logs (a phone may log against a version superseded while it was offline); deleted ones don't.
- A quick log is text only; `payload.tracker_id`, if present, must be an existing tracker (D-028).
- `ts` defaults to now; backdating is allowed. Listing filters on `ts` with `from` inclusive and `to` exclusive, oldest first, up to 10 000 rows.
- Every timestamp a client sends must include a time zone and is stored and returned in UTC.

**D-042 — Tasks API rules** · 2026-10-22 · accepted
Settled while building P1-06:
- A task is one-off (`due_date`, which may be empty for "someday") or repeating (`starts_on` + `rrule`, no `due_date`). Mixing them is refused.
- Repeat rules are RFC 5545 without DTSTART, day-level only (daily, weekly, monthly, yearly; no hours or minutes), stored upper-case. Parsed with python-dateutil (3.x; `types-python-dateutil` for mypy).
- Completing a one-off task writes a `task_done` event and sets the task to `done`. Completing a repeating task needs the `occurrence_date`, which must be a real occurrence; the task stays `open`. Completing twice (or the same occurrence twice) is a 409. The same checks apply to `task_done` events posted directly or via sync.
- `GET /api/tasks/today?date=` returns `today` (one-off tasks due that day, open or done, plus repeating tasks occurring that day, each with `done`) and `still_open` (earlier one-off tasks still open, oldest first). Archived and deleted tasks never appear; repeating tasks never carry over (D-029). Without `date` it uses the laptop's date, so the app always sends its own.
- Undo of a completion is the client tombstoning the event and, for one-off tasks, setting the task back to `open` (works offline; arrives via sync).
- `task_skipped` events aren't accepted yet: no screen creates them.

**D-043 — Nodes API in Phase 1: unprocessed captures** · 2026-10-22 · accepted
Settled while building P1-07:
- Only `note`, `idea` and `source` (a link) can be created, with status `active` or `archived`. A thought can switch between note and idea; a link stays a link.
- The server owns `metadata`: `processed: false` on every capture (D-022), and for links a `kind` read from the URL alone (`video` for YouTube, `paper` with `arxiv_id` for arXiv, `pdf` for a .pdf path, otherwise `web`). Nothing is fetched.
- A link needs an http(s) `source_url`; other types can't have one. A shared title goes in `title`, shared text or the user's note in `body`.
- `title` is optional: it defaults to the body's first line (without a heading mark, cut to 120 characters) or, for a link, the URL.
- Listing is newest first, filtered by type, area and status.

**D-044 — `rrule` (npm) approved for the frontend** · 2026-10-22 · accepted
Today is built from local data offline (P1-12, P1-15), so the app expands repeat rules itself. It must match the backend's rules (D-042): day-level RFC 5545 rules with `starts_on` as DTSTART.

**D-045 — Sync push and pull details** · 2026-10-22 · accepted
Settled while building P1-08 (protocol in ARCHITECTURE §4):
- **Cursor gap fixed by serialising writers.** The `server_seq` trigger takes a transaction-scoped advisory lock before `nextval()`, so writes to syncable tables commit in `server_seq` order. Chosen over transaction-id snapshots because it's simple and provably correct; with one user and short requests the wait is negligible. Revisit only if write contention ever shows up.
- **Last-write-wins on `updated_at`.** Newer wins and bumps `server_seq`. Older loses and is logged to `sync_conflicts` (kept and discarded versions). Same age: the stored row stays; it's logged only if the content differs. Re-sending the same version does nothing, so pushes are idempotent. Losers count as accepted: the client clears them and pulls the winner.
- **Per-change savepoints and reasons.** A bad change is rejected with a reason; the rest of the batch applies. Changes are applied parents first, stable within a table.
- **Validation:** the REST rules, but parents need only exist; tombstones get structural checks only; a metric's type still can't change. `server_seq` and node `metadata` from clients are ignored.
- **Synced tables in Phase 1:** areas, trackers, metrics, nodes, tasks, events. Edges, companion facts and attachments join with their APIs.
- Batches up to 500 changes; pull pages up to 1000 rows.

**D-046 — Design foundation as built (P1-09)** · 2026-10-22 · accepted
- **Light `--ink-muted` and `--line-strong` darkened** (`#6B5638` → `#5E4B31`, `#86704C` → `#796545`), along their own hue. Measured on the rendered paper, the age mottling pulled them below 4.5:1 and 3:1; they now pass on 99% of paper pixels at 360 and 1280 px. Dark theme unchanged. Numbers and method in `design-system.md` §1.
- **Texture stays a live SVG layer**, not pre-rendered WebP. It's fixed, so scrolling never repaints it: with a 4× CPU throttle at 360×800, scrolling showed no difference with or without it (p95 frame 11 ms, no frame over 33 ms), and a theme switch repaints in about two frames either way. Re-check on the real phone in P1-19.
- **Fonts: Latin only**, from the fontsource packages: Fraunces "full" (opsz, wght, SOFT, WONK; 121 KB + 150 KB italic) and Commissioner weight (37 KB). Preloaded and precached by the service worker.
- **`data-theme` always holds the resolved theme** (light or dark, never absent), set before first paint by a small script in `index.html`. Tokens and Tailwind's `dark:` variant then agree, including when following the system.
- `tokens.css` and the Tailwind theme are generated from `design-system.md`, and a test fails if they drift; the texture colours mirrored in TypeScript are checked the same way.

**D-047 — TanStack Router; no taste skill** · 2026-10-22 · accepted
- Client-side routing uses **TanStack Router**: same family as TanStack Query, with typed routes and typed search params (the `?state=` dev switch on every screen).
- **No taste skill.** DESIGN_WORKFLOW recommended `minimalist-ui`, which no longer exists in taste-skill; the remaining `design-taste-frontend` is experimental. The specs (`SCREENS.md`, `design-system.md`, `DESIGN.md`) are precise enough on their own, so the build follows them directly.

**D-048 — App shell as built (P1-10)** · 2026-10-22 · accepted · app icon superseded by D-058
- **Composed, not designed, and flagged for review:** the app icon (the loader's planet arc, boulder and moon on paper; `frontend/public/icons/icon.svg`), the More screen (list rows), and the "Coming in a later phase" copy for Brain, Journal, Goals and Review.
- **Navigation:** a bottom tab bar on phones and tablets, an 88 px left rail from 1024 px. Breakpoints follow DESIGN.md §8: Tailwind's `sm` is redefined to 600 px; `lg` is 1024 px. Reading content is capped at 680 px.
- **Laptop reachability** is a `/health` poll (every 30 s, and on `online`/`offline` events) until the sync engine (P1-12) also reports pending changes. Before the first answer the pill reads "Waking the laptop…" (the loader's own status copy).
- **New token `--scrim`** for the sheet backdrop, from SCREENS §3.2's values (light `rgba(43,31,18,0.32)`, dark `rgba(0,0,0,0.50)`), added to `design-system.md`.
- **Service worker:** the shell, fonts and icons are precached; any app path falls back to the cached `index.html`, except `/api`, `/health`, `/share-target` and the docs. The share target is declared in the manifest; P1-16 handles it.
- **Persistent storage** is requested on every launch until the browser grants it.
- **Dev switches:** `?state=` (kept across navigation), plus `?sheet=open`, `?toast=show`, `?texture=off` and `?probe=paper` on the styleguide.

**D-049 — Loader and quotes as built (P1-11)** · 2026-10-22 · accepted
- **Quotes:** 14 in `frontend/src/content/quotes.json`, each an exact excerpt checked against the full public-domain text named in the entry (Long's Epictetus and Marcus Aurelius, Ross's Aristotle, Müller's *Dhammapada*, Gummere's Seneca, Common's Nietzsche; all published before 1929). The only edits allowed are a capital first letter for a mid-sentence excerpt and a closing full stop. No Kafka yet: the aphorisms are still in US copyright and the rest needs our own translation. Each entry also carries a `source` URL.
- **Motion:** one `requestAnimationFrame` clock drives the planet, both legs and the bob, as pure functions of time (`features/loader/geometry.ts`). Tests prove the interpolation reproduces all four drawn key frames and that the planted ankle moves at ground speed (within 0.5%) on the ground line. The shrubs come straight from the planet-layer asset; the orbit uses `var(--ink-muted)`, so it follows the D-046 token change.
- **Layout:** the quote is centred (max 560 px), then "{author} · *{work}* {locator}" and "tr. {translator}"; the drawing is bottom-anchored and the planet bleeds off both edges. "Tap anywhere to continue" is the real (focused, ring-less) button for keyboards and screen readers; Esc also continues.
- **Cold start** waits for fonts for now (P1-12 adds the local store). It shows no status line, because nothing is being fetched; the status line is for real reasons such as "Waking the laptop…" or "Syncing 24 changes…".
- **Dev:** `?loader=show` and `?loader=still` keep it up until tapped.

**D-050 — Offline store and sync engine as built (P1-12)** · 2026-10-22 · accepted
- **Dexie store** (`frontend/src/lib/db.ts`): the six Phase 1 synced tables, `outbox`, `meta` (pull cursor, device name) and `rejected` (changes the laptop refused, with its reason, for the "needs a look" state).
- **Repository** (`lib/repo.ts`): create / update / remove (tombstone) / restore (Undo) write the row and its outbox entry in one transaction. A newer edit of a row replaces its older queued entry (rows sync whole). `updated_at` always moves forward, even within a millisecond. `origin_device` is `phone-xxxxxx` or `web-xxxxxx`, fixed per device.
- **Push** clears only the outbox entries it sent (an edit made meanwhile stays queued); rejected changes move to `rejected`. **Pull** applies each page and its cursor in one transaction, with client-side last-write-wins (an unsynced newer local edit stays; ties go to the server's copy).
- **When it runs:** on open, on returning to the foreground, on `online`, every 60 s, and on demand. While unreachable it retries after 5 s, 15 s, 30 s, 1 min, 2 min, then every 5 min.
- **Pill:** the outbox count is the "waiting to sync" number. A 401 shows "Sign in to sync" (until login exists, P1-13), and refused changes show "{n} changes need a look", both in the attention colour. These two lines aren't in SCREENS §15; flagged for review.
- **Cold start** now waits for the store to open as well as the fonts.
- **Dependencies:** `fake-indexeddb` (dev only, for tests) and `dexie-react-hooks` (for screens from P1-14) approved.

**D-051 — Login and Settings as built (P1-13)** · 2026-10-22 · accepted
- **Login doesn't gate the app.** Capture works without it; signing in only lets the device sync. You reach it from the pill's "Sign in to sync" (now a link) and from Settings. Wrong token: "That token doesn’t match. Check SPARK_API_TOKEN in the laptop’s .env." (plain text, no red).
- **Settings API:** `GET/PATCH /api/settings` (display name, 1–40 characters, unknown keys refused). The name is cached on the device so the greeting works offline; editing needs the laptop (D-030).
- **Settings rows** follow SCREENS §14.1: Sync ("Synced 2 min ago" · "Syncing 3…" · "Not synced yet"), Waiting to sync, Laptop ("Reachable" · "Offline since 18:20" · "Not set up yet" · "Reachable · sign in to sync") and **This device** (storage persistence; new row). The AI queue row and "Always dark in Journal" wait for Phase 2.
- **Composed, not designed, flagged for review:** the login screen and its copy, the **Switch** primitive (44 × 26 pill, ink when on), the "Your name" section, the "This device" wording ("Kept safe on this device" / "May be cleared if space runs low" / "Can’t be protected in this browser"), the empty levels line, and the export caption (D-031 replaced SCREENS' "Markdown for notes and journal, JSON for trackers and the graph").
- **Export everything** is shown disabled until P1-18 builds `POST /api/export`.
- **TanStack Query** is used for laptop-only data (settings, session) with no retries; synced data is read from Dexie with `dexie-react-hooks`.
- **Session check:** the cookie survived an API restart and a browser restart (fresh browser with the saved cookie: 200; without: 401).

**D-052 — Tracker builder as built (P1-14)** · 2026-10-22 · accepted
- **One screen.** The Track tab is both the overview and the builder: SCREENS §7.2's layout (area groups, tracker panels with a cadence chip, metric rows with a type summary, "+ Add metric / tracker / area"), solid because it's yours, edited in place through sheets. An "Archived · n" list restores anything archived.
- **Spark's sketch is hidden in Phase 1** (no LLM yet; a greyed button would be a false promise). First run instead offers **Add the starter check-in** (primary) and **Build it myself**, with Phase 1 body copy: "Start with a simple daily check-in, or build your own areas and trackers." (flagged).
- **Starter check-in:** area "Health" (reused if it exists) → daily tracker "Check-in" → Energy and Mood (1–5; ends "drained/full" and "low/bright") and One line (text).
- **Reordering** is Move up / Move down in each sheet (keyboard and phone friendly; drag can come later).
- **Changing a metric's type** happens on the device as a new version (`supersedes`, `version + 1`) with the old one archived, in one transaction; the sheet explains it in one sentence.
- **Client rules mirror the server's** (`features/track/rules.ts` ↔ `tracking_rules.py`), so problems show before sync.
- **API types are generated** (`just api-types`: OpenAPI → `src/lib/api-types.ts`, committed).
- **Outbox ordering fix (found by the offline test):** a re-queued row now keeps its place in the outbox, and a push only clears an entry that still holds the version it sent. Before, archiving a metric moved it behind its own new version, and the laptop refused the new version as referring to something missing. The server now also retries, once at the end of a batch, any change that only failed because it refers to a row later in the same batch.

**D-053 — Today as built (P1-15)** · 2026-10-22 · accepted
- **Built from the device.** Trackers, tasks and logs are read from Dexie and every write goes through the repository, so all of Today works offline. The view is one pure function (`features/today/data.ts`, `buildToday`) that mirrors `tasks.py`'s `tasks_for_day`.
- **Repeat rules** are expanded on the device with `rrule` (D-044). One shared fixture, `frontend/src/lib/recurrence.cases.json` (14 rules over 2½ years, dates generated from `occurs_on`), is checked by both a pytest and a Vitest, so the phone and the laptop can't drift apart.
- **One log per metric per day.** The first change creates a `metric_log` event; later changes edit it in place (DATA_MODEL: a correction is an edit); clearing it (tapping the chosen chip or moon again, or emptying a text field) tombstones it. Saves are debounced 400 ms and flushed when the panel unmounts or the page is hidden, so nothing is lost.
- **Undo on every log and completion.** A burst of changes is one edit with one "Logged" toast, and Undo puts the log back as it was before the burst. Text fields announce on blur or Enter rather than mid-typing. Completing a task shows "Done" with Undo. Tapping a done task's circle again reopens it.
- **Steppers start from the last value.** From "–", "+" gives the metric's last logged number (else its target, else one step) and "−" one step under it, so logging 7½ h of sleep is one or two taps, not fifteen.
- **Backdating (proposal, flagged):** "Log for yesterday" at the end of the log section opens `?day=yesterday`. A status line says "Logging for yesterday, Wednesday 21 October"; the path and the panels show yesterday (its tasks, its trackers due, its values), with "Back to today" to return. The header, note and dock stay on today. A backdated log or completion is stamped at midday local. Only yesterday; the quick log is always "now".
- **Consistency and levels** (`lib/stats.ts`, shared with P1-17). Days this week count from Monday. Best run is by cadence: consecutive days (daily, whenever), consecutive weeks (weekly), consecutive due days (chosen days). It's shown only from 2, and "0 days" is never shown. Levels are per area: +10 per log, +20 per completed task, level = floor(sqrt(XP / 100)), shown only from level 1 and only when the area has levels on. Every version of a metric counts towards its tracker's history.
- **Companion note:** seven canned lines (flagged), one per day, and the welcome-back line for the whole day after 3+ days away. The last-opened day is kept on the device.
- **Layout.** Two columns from 600 px: the header, note and path on the left, the trackers on the right. On desktop the quick-log field sits at the top of the main column. On phones and tablets the dock row is portalled into the shell's bottom region above the tab bar (`app/dock.ts`), and `--dock-extra` lifts the page padding and the toast.
- **Composed, flagged for review:** the first-run copy ("Start with a simple daily check-in, or build your own areas and trackers." / [Set up trackers], following D-052 since there's no sketch in Phase 1), "Log more · N", the "Other" duration field (an inline minutes field), and hiding level 0. Equal-width chip rows use 8 px side padding so "15 min" fits at 360 px.
- **The capture "+"** focuses the quick-log field until P1-16 builds the sheet.

**D-054 — Quick capture as built (P1-16)** · 2026-10-22 · accepted
- **One sheet for the whole app**, mounted in the shell and opened through a small store (`features/capture/store.ts`). All the fields live in one draft, so switching type keeps the text in the new type's main field (lines are joined with a space when it moves to a one-line field).
- **Types in Phase 1:**
  - **Thought:** an `idea` (default) or `note` node, titled from its first line.
  - **Link:** a `source` node with the shared title, the note as body, and the kind read from the URL. "example.org" gets `https://`.
  - **Quick log:** a `quick_log` event, with `payload.tracker_id` when a tracker is chosen.
  - **Task:** one-off (`due_date`), or repeating when days are picked (`starts_on` + `FREQ=WEEKLY;BYDAY=…`, or `FREQ=DAILY` for all seven).
  - **PDF:** shows "Coming in a later phase" and can't be saved.

  `features/capture/rules.ts` mirrors `nodes.py` (title, URL kind), tested on the backend's own URLs.
- **Absent until Phase 2, not greyed:** companion suggestions, "Suggest a time" and "Also save the PDF". There's no LLM or file storage yet, so a disabled button would be a false promise (as with the sketch, D-052).
- **Drafts** are kept on the device (`meta`) when the sheet closes with content, and come back with "Draft restored". Saving, or closing with nothing typed, discards the draft. A share replaces a waiting draft in the sheet.
- **Openers:**
  - Today's dock "+" and the desktop "+" beside the quick-log field (tap: Thought; long press, 500 ms: the last-used type).
  - A "+" in the Track, Brain and Journal headers on phones and tablets, and one under the desktop rail.
  - Plain **N** when focus isn't in a field, and Cmd/Ctrl+N, which we try to claim. The UI names only "N" ("Capture (N)"), since Cmd/Ctrl+N isn't confirmed to work in a browser tab (SCREENS §3.1).
- **Share target:** `public/share-target.js` is added to the generated service worker with Workbox's `importScripts` (no new dependency). It reads the POST, keeps title, text, url and file names in Cache Storage, and redirects to "/". The app opens the sheet pre-filled on start and on returning to the front. A URL found inside the shared text counts as the link (how Chrome and YouTube share on Android), and a note that only repeats the title is dropped. Shares with no known source say "Shared with Spark" (flagged).
- **The sheet follows the visual viewport,** so the Save row stays above the on-screen keyboard. The sheet's open effect no longer re-runs when its parent re-renders, which used to move focus back to the first field.
- **Toasts:** "Saved", or offline "Saved on this phone · {n} waiting to sync", both with Undo (a tombstone).

**D-055 — Metric history as built (P1-17)** · 2026-10-22 · accepted
- **Route** `/history/$metricId`, with `?range=90` and `?view=table` in the URL. It belongs to the Track tab. You open it from a tracker's name or caption on Today, and from the caption now shown under each tracker on Track (the first metric; the others are one tap away under "related").
- **Computed on the device** (`lib/history.ts`). One value per day: the day's latest log, as on Today. A metric's history includes earlier versions of the same type. Proposed logs don't count.
- **Summary sentence:** the middle half of the days (25th to 75th percentile) at the metric's own grain ("Most days fall between 7 and 8 h."). A scale reads "Mostly 3 to 4 out of 5.", yes/no "Yes on 12 of 20 logged days.", and a choice gives its most common answer. With no logs: "Nothing logged in the last 30 days." It never judges.
- **Caption:** "{n} of the last 7 days logged · best run {n}", with the best run by cadence from `lib/stats.ts`. It says "days" even for sleep ("nights" would need to know what a metric measures). Any part that would be 0 is left out.
- **Charts are inline SVG, no library.**
  - Lines: 2 px for 30 days and 1.5 px for 90, broken at missing days, a lone day drawn as a 5 px dot.
  - Three gridlines at round steps (1, 1.5, 2, 2.5, 3, 4 or 5 × 10ⁿ).
  - Only a per-day aim is drawn, as a dashed "aim 7½" with a halo; a weekly aim isn't a line on a daily chart.
  - The tooltip shows the date, the value and the tracker's other metrics that day. The crosshair follows the pointer, a tap, or the arrow keys.
  - Calendars run Monday first, each cell its own hit target. "Not logged" is a dotted outline.
  - The table view is a real `<table>` of the logged days, newest first.
- **One XP rule**, `areaXp` in `lib/history.ts`, now also used by Today: +10 per live log and +20 per completed task in the area, counting only live trackers and metrics.
- **Footer:** "Health · Level 5" (just the area name at level 0) and "Turn off levels for Health", which sets `gamified` off on the device with an Undo toast, "Levels off for Health". The footer is hidden when levels are off.
- **Composed, flagged for review:** the "Back" link, the summary wording, "days" instead of "nights", the empty and removed-metric copy, the levels toast, the caption links on Track, and history living under the Track tab.

**D-056 — Export and backup as built (P1-18)** · 2026-10-23 · accepted
- **`pg_dump` runs inside the `spark-db` container** (`docker exec spark-db pg_dump --format custom`), chosen by the owner: nothing to install on Windows, and the dump always matches the server's version. The API writes it to `EXPORT_DIR/db/spark-YYYY-MM-DD-HHMM.dump` through a `.partial` file and keeps the newest 30. Restoring is `pg_restore` into a fresh database (`docs/BACKUP.md`).
- **`EXPORT_DIR`** is `C:/Users/singh/spark-export` on this laptop. Unset, `POST /api/export` answers 409 with a plain reason and Settings says "Set EXPORT_DIR in the laptop’s .env first".
- **Nightly means "first chance after 03:00".** APScheduler (3.x, in the API process) checks every 15 minutes, and 2 minutes after start, whether an export has finished since the latest 03:00 laptop time; if not, it exports. A laptop asleep at 3 exports when it wakes. A manual export counts. One export runs at a time.
- **What's written** (live rows only; archived ones included, tombstones left out):
  - Markdown per node (`brain/`) and per task (`tasks/`), named by title (made safe for Windows; a clash gets the short id), with YAML front matter written as JSON values. Links are `[[file name]]`.
  - CSV per metric (every version its own file), plus `quick-logs.csv`, `tasks.csv` and `task-completions.csv`. Values in the units people use: yes/no, durations in minutes, scales "of 5". Date and time in laptop time beside the UTC timestamp. UTF-8 with a BOM for Excel. Text Excel would run as a formula gets a leading `'`. Proposed logs (Phase 2) are left out.
  - `trackers.json` (areas → trackers → metrics, with each metric's CSV path) and `export.json` (the last result, read by Settings).
- **Files are rebuilt in a staging folder and swapped in**, so deleted things leave the export. Only the export's own names are replaced; anything else in the folder (e.g. a `.git` for history) is kept.
- **A failed backup doesn't fail the export.** The files are written either way, `dump_error` explains (e.g. Docker isn't running), and Settings shows it in the attention colour. A file that can't be written (open in Excel) is a 409 with "close it and export again".
- **Settings:** "Export everything" runs it ("Exporting…", then "Exported"), shows "Last export 2 min ago, to C:\…" (", overnight" for the nightly one), and "Needs the laptop" / "Sign in to export" when it can't run. Composed and flagged: this copy, the new section caption, and the backup line.
- **Dependency:** APScheduler 3.11 (approved in D-037); it has no type hints, so mypy ignores its imports.

**D-057 — Phone setup, serving and the Phase 1 audit (P1-19)** · 2026-10-23 · accepted
- **Tailscale:** the laptop is `spark` (key expiry disabled), the phone `oneplus-nord-4`; HTTPS certificates and MagicDNS on. The app lives at **https://spark.tail0f1784.ts.net**, tailnet only. `tailscale serve --bg 8000` was set once and survives restarts; Funnel is never used.
- **One production process.** `just serve` builds the PWA and runs `app.serve:app` on 127.0.0.1:8000: the API plus `frontend/dist`. App routes get `index.html` (no-cache), Vite's hashed `assets/` are cached for a year, everything else (service worker, manifest, icons) is revalidated so updates arrive. Unknown `/api/*` paths stay 404s. A share posted to `/share-target` before the service worker exists redirects to `/`. `just dev` remains for development; both use port 8000.
- **Setup and checklist** are in `docs/SETUP_PHONE.md`. The checklist uses a throwaway **Test** area, archived afterwards, so test entries don't mix with real tracking.
- **Screenshot pass:** 268 screenshots of every Phase 1 screen (Today, yesterday, Track, history for each metric type and 30/90/table, Brain, Journal, More, Goals, Review, Settings, Login, the capture sheet's five types, the loader) at 360×800 and 1280×800, light and dark, in all five dev states, against a throwaway seeded database (a second Vite on :5174 with `SPARK_API` pointing at an API on :8001).
- **`web-design-guidelines` audit** (the guideline list fetched from vercel-labs/web-interface-guidelines; the skill itself wasn't installed). Fixed: a "Skip to content" link; `touch-action: manipulation` and an ink-tinted tap highlight on controls; `overscroll-behavior: contain` in sheets; the `theme-color` meta now follows a theme chosen in Settings, so Android's status bar matches. Already passing: labels, focus rings, no `transition: all`, no clickable divs, safe-area insets, zoom allowed, paste allowed, reduced motion, curly quotes and ellipses, Intl dates. Not applied because the design docs win: Title Case (sentence case, DESIGN §3) and confirmation dialogs (Undo, D-018). Left for review (DESIGN_REVIEW): hover feedback on secondary buttons and chips, the "aim 7½" label crossing the line near the chart's edge, and long choice labels ("home-cooked") breaking inside equal-width chips at 360 px.

**D-058 — Sisyphus on every cold start; new app icon** · 2026-10-23 · accepted · supersedes the cold-start part of D-035 and the icon in D-048 · hold time changed by D-059
The owner wants the loader and its quote every time Spark opens, not only when opening is slow. On the phone the app was ready within 400 ms, so the loader never showed; what showed was Android's splash with the old boulder icon.
- **Every cold start:** shown at once and held 4 s from its first frame (longer only if the app is still loading). Tap anywhere skips. Returning from the background isn't a cold start. Other waits keep D-035 (after ~400 ms, at least ~2.5 s).
- **No gap after Android's splash:** `index.html` paints frame 1 (`sisyphus-frame-1-contact.svg`, inlined at build time by a Vite plugin, colours turned into theme tokens) before any JavaScript runs. The loader replaces it in the same place on its first render: the drawing doesn't fade, only the quote and hint do, and the animation starts from that exact pose. Measured: frame at ~30 ms, loader at ~40 ms, app at ~4.04 s.
- **Settings → Appearance → "Sisyphus when Spark opens"**, per device and on by default (stored like the theme, D-030; `index.html` reads it before first paint). Off: cold starts follow D-035 again. `?loader=off` skips it for screenshots and tests.
- **The hint is very light:** "Tap anywhere to continue" in `type-caption` and `--ink-dim`. `--ink-dim` is meant for disabled text, so this falls below 4.5:1 on purpose; it's a hint (the whole screen is the tap target, and the real button stays focused for keyboards and screen readers). Flagged.
- **New app icon "A · Literal"** (a diamond, an inner square and an Egyptian-blue four-point star): the set from Claude Design lives in `frontend/public/icons/`, and the `<head>` tags and manifest icons are exactly as in its README (`design/icons/README.md`, with the generator in `design/icons/tools/`). Android 13+ gets a monochrome themed icon. The old boulder icon and `favicon.svg` are deleted. The star's blue is the brand mark, an exception to D-016's "blue is only the companion".
- **In-app logo:** nothing in the app UI showed a logo, so `spark-mark-mono.svg` isn't used yet; it's ready for wherever one is wanted.

**D-059 — The cold-start loader holds 8 s** · 2026-10-23 · accepted · changes D-058
After trying it, the owner wants longer with Sisyphus and the quote: the cold-start loader now holds until 8 s after its first frame (`COLD_START_HOLD_MS` in `frontend/src/lib/splash.ts`), still skippable with a tap and switchable off in Settings ("about 8 seconds").

---

## Phase 2 decisions (answers to PHASE_2_PLAN's "Decisions to settle", 2026-10-23)

**D-060 — Phase 2 runs alongside the Phase 1 gate** · 2026-10-23 · accepted · changes ROADMAP's "don't start the next phase until the gate passes" for Phase 2 only
The 14-day logging began on 2026-10-23. Waiting two weeks to build adds nothing, because the gate tests use, not code. So all of Phase 2 is built now, in the plan's order, while the logging carries on. Two guard rails:
- a bug found while logging comes before the next Phase 2 ticket;
- the Phase 2 gate can't count as passed until the Phase 1 gate has.

**D-061 — Phase 2 model candidates** · 2026-10-23 · accepted
The laptop is CPU only (i5-1340P, 16 GB), so the candidates are small.
- **Instruction models:** `qwen3:4b` and `gemma3:4b` (or a newer model of the same size from either family, if the live Ollama library has one), with `llama3.1:8b` (already pulled) as the 8B reference.
- **Embedding models:** `nomic-embed-text` (768 dimensions) and `qwen3-embedding:0.6b` (up to 1024).
- About 6.7 GB to download. P2-01 checks the exact tags and sizes on ollama.com and asks before each pull, then benchmarks them. The embedding choice fixes `EMBED_DIM`; per-task models come from the evals (P2-24).

**D-062 — Phase 2 dependencies** · 2026-10-23 · accepted · extends D-037's approved list
Each is added by the ticket that first needs it.
- **Backend:** `openai` (the OpenAI-compatible client for Ollama), `httpx` (moves from dev to runtime: the Ollama check, arXiv and Semantic Scholar), `pgvector`, `trafilatura`, `pymupdf` (AGPL, fine for personal use), `pyyaml` (prompt front matter), `python-multipart` (file uploads).
- **Frontend:** `react-markdown`, plus `sigma`, `graphology` and `graphology-communities-louvain` (D-065).
- **Not added:**
  - an editor library, because edit mode is a plain Markdown textarea (SCREENS §6.4), so TipTap and CodeMirror leave ARCHITECTURE §9;
  - a tokenizer, because the ~4 characters per token estimate packs chunks;
  - nltk, because sentence splitting is our own, with tests;
  - an XML library, because the standard library parses arXiv's Atom feed;
  - `d3-force`, because collision nudging is our own;
  - `remark-gfm`.

**D-063 — Our own Postgres job queue** · 2026-10-23 · accepted · settles ARCHITECTURE §5's either/or
No `procrastinate`. The `jobs` table gains three columns in P2-02:
- `run_after`, for backoff;
- `dedupe_key`, unique while a job is queued or running, so a re-sent sync can't enqueue the same work twice;
- `lease_until`, so a job left `running` by a crashed worker returns to `queued`.

Claims use `FOR UPDATE SKIP LOCKED`, ordered by priority, then age. One LLM job runs at a time, Ollama is checked before claiming, and the two retry policies from ARCHITECTURE §5 apply. All of it is our own code, fully tested.

**D-064 — The worker is its own process, started with the app** · 2026-10-23 · accepted
`python -m app.worker`, run alone with `just worker`. `just serve` and `just dev` start it beside the API with `concurrently`, so the phone's setup stays one command and a long job never slows the API or dies with an API restart. The worker owns the Phase 2 schedules (the nightly radar, fading suggested links after 30 days). The nightly export stays in the API (D-056). Starting with Windows comes later.

**D-065 — The Brain graph renders with Sigma.js** · 2026-10-23 · accepted · confirms ARCHITECTURE §9
Sigma.js (WebGL) and graphology, chosen by the owner over plain SVG.
- The SCREENS §4 look (the six node shapes, dashed accent links, label backings) is built as Sigma node and edge programs.
- The layout is ours: the deterministic radial layout, computed in tested pure functions with a light collision nudge before first paint.
- Keyboard and screen-reader access (§4.6) comes from a DOM layer of real buttons over the nodes, plus the panel's Linked list.
- Louvain (graphology-communities-louvain) clusters the "Everything" view.
- Any `@sigma/*` add-on is asked about in P2-15.

**D-066 — Phase 2 design defaults confirmed** · 2026-10-23 · accepted · resolves the Phase 2 items in DESIGN_REVIEW §A
- **Journal always dark:** a per-device setting, on by default (D-030).
- **Offline:** Think with me is hidden; Distill becomes "Distill when the laptop's back" and queues a `distill_requested` event (D-023, C5).
- **Tracker sketch:** inline progress ("Sketching your trackers… this can take a minute"), never the full loader.
- **PDFs:** 50 MB limit with a calm inline message. Big PDFs are read at the lowest queue priority, with progress ("Reading page 120 of 400"). Offline, the file waits on the phone until it uploads.
- **Graph caps:** at most 12 labelled 1-hop nodes (kept first, then recency), then a "+n more" cluster; at most 16 faint 2-hop nodes.
- **No push notifications** for research matches; they surface on Brain and in the weekly review.
- **An unresolved `[[link]]`, when tapped,** creates an empty note with that title and opens it in Edit (SCREENS §6).

**D-067 — Default models: `qwen3.5:4b` and `nomic-embed-text` (768)** · 2026-10-23 · accepted · from P2-01 · default instruction model superseded by D-090
Measured on this laptop (`docs/evals/baseline.md`, `backend/scripts/llm_bench.py`):
- **Ollama upgraded 0.20.5 → 0.40.8** (winget, with the owner's go-ahead), because the newer same-size models in D-061 need it. The candidates became `qwen3.5:4b` and `gemma4:e4b`.
- **Embedding: `nomic-embed-text`, `EMBED_DIM=768`.**
  - About 4× faster than `qwen3-embedding:0.6b` (1.19 vs 0.31 chunks a second at ~500 tokens).
  - Best on the idea → abstract sniff test (8/8 vs 7/8).
  - The smallest of the two.
  - Documents and queries get its `search_document:` / `search_query:` prefixes.
- **Default instruction model: `qwen3.5:4b`, with thinking off for background tasks.**
  - Fastest at generating (8.7 tok/s), fastest to load (11 s), smallest in memory (3.4 GB resident).
  - Level with the others on schema-constrained JSON.
  - `gemma4:e4b` commits 7.7 GB for no measured gain; `llama3.1:8b` is the slowest everywhere.
  - Both stay installed for the per-task evals (P2-24).
- **Prompt processing (~40 tokens a second) is the bottleneck,** so prompts stay short. Chat with notes and Think with me take tens of seconds before the first word, and they stream.
- **The benchmark talks to `127.0.0.1`, not `localhost`.** On Windows, `localhost` tries IPv6 first and costs ~2 s per request. The LLM client config (P2-04) uses `http://127.0.0.1:11434` for the same reason.

**D-068 — Phase 2 schema as built (P2-02)** · 2026-10-23 · accepted
- **Migration `0003`** adds:
  - `jobs`, with D-063's `run_after`, `dedupe_key` and `lease_until`, a unique index on `dedupe_key` while queued or running, and a claim index;
  - `chunks`: `vector(768)`, HNSW cosine and GIN full-text indexes, unique (`node_id`, `kind`, `seq`);
  - `radar_queries`, with `created_at`;
  - `attachments`: syncable, with the 50 MB and sha256 checks in the database.

  It creates the `vector` extension and drops it on downgrade. `pgvector` 0.5.1 is the Python package (D-062); it works without numpy.
- **Chunks are written before they're embedded,** so `embedding` and `embedding_model` are nullable (DATA_MODEL said `not null`).
- **`edges` and `attachments` sync** (D-045's list grows). Push applies them after nodes and before tasks.
  - **Server-owned and ignored from devices:** an edge's `reason`, `score` and `expires_at`, and an attachment's `storage_path`.
  - **Edges:** devices make `manual` links and keep or dismiss suggestions; Undo puts a suggestion back. A device can't create a suggestion or turn its own link into one. A link's ends and type never change, and a link can't point at its own node. A duplicate live link is refused with "Those two are already linked that way."
  - **Attachments:** the file (`node_id`, `sha256`, `size_bytes`) never changes; renaming is fine.
- **No new tables for research matches or dismiss memory.** A match is a suggested `source` node plus a suggested edge to the idea. A dismissed edge stays live as the memory that the pair is never suggested again.
- **The phone's store is version 2** (`edges`, `attachments`). Its upgrade clears the pull cursor, so the device pulls everything once and gets any rows of the newly synced tables that the laptop already had. Last-write-wins makes the re-pull harmless.

**D-069 — Job queue and worker as built (P2-03)** · 2026-10-23 · accepted · details in ARCHITECTURE §5
- **The claim token is `(id, attempts)`.** Finishing, retrying or extending a lease only works while that claim is current, so a dead worker's late result is dropped. Nothing is lost (its lease expires and the job is requeued) and nothing is applied twice.
- **Leases:** 2 minutes, extended every 40 s while a handler runs. Expired leases are recovered every 30 s. A job that has stopped the worker 4 times is parked, so a job that kills the worker can't loop forever.
- **One LLM job at a time** through a Postgres advisory lock, which holds across worker processes too. Non-LLM jobs run around it.
- **Ollama** is checked only when LLM work is waiting; while it's down the checks back off from 5 s to 5 min.
- **Outcomes:**
  - `InvalidOutput`: one retry with the error, then parked.
  - Network errors and timeouts: retries after 30 s, 2 min and 10 min, then parked.
  - `Park`: parked at once, with the reason.
  - An unexpected exception: `failed` without retrying, because retrying a bug changes nothing.
- **Ctrl+C** hands the running job back without counting the attempt.
- **Jobs of kinds that have no handler yet stay queued,** so captures synced from now on wait and are processed once their handler exists (P2-07 onwards).
- **After a sync push,** in the same transaction:
  - new or edited captures queue `ingest_node` (priority 100; edits that change no text queue nothing);
  - new quick logs queue `map_quick_log` (50);
  - `distill_requested` queues `distill_journal` (50).

  The dedupe key is per row.
- **Processes:** `just worker`. `just serve` runs `serve-api` and `worker` together through `concurrently`, and `just dev` adds the worker to the API and Vite.
- **Config:** `OLLAMA_BASE_URL` (default `http://127.0.0.1:11434/v1`), `LLM_MODEL`, `EMBED_MODEL` and `EMBED_DIM` are read by the settings. The worker warns if `EMBED_DIM` differs from the `chunks` column. `httpx` is now a runtime dependency (D-062).

**D-070 — LLM layer as built (P2-04)** · 2026-10-23 · accepted · details in ARCHITECTURE §7
- **Private content forces local.** `route()` sends a private request for an externally routed task to the local model, and refuses (`PrivateRoutingError`) any private request whose host isn't loopback, including an `OLLAMA_BASE_URL` pointed at another machine. The client checks again just before sending. Both are tested.
- **Routes** come from `LLM_ROUTES` (JSON per task: `provider`, `model`), plus `LLM_EXTERNAL_BASE_URL` and `LLM_EXTERNAL_API_KEY` for one external OpenAI-compatible provider. By default everything runs locally on `LLM_MODEL`.
- **Thinking is off for local models** (`reasoning_effort="none"`). Measured: with thinking on, `qwen3.5:4b` used all 200 tokens thinking and returned nothing (36 s); with it off, it gave valid JSON in 3 s. `think: false` is ignored on Ollama's OpenAI-compatible endpoint.
- **One retry for invalid output, at the job level.** `structured.py` raises `InvalidOutput` with the validation errors and the start of the answer. The worker's retry (D-069) passes that back to the model (`RETRY_NOTE`), then parks the job.
- **Prompt format:** YAML front matter (`task` and `version` must match the path), then `## system` and `## user`, with `$name` variables (`string.Template`), so JSON in a prompt needs no escaping. This replaces the `{{ }}` sketch in `prompts/README.md`.
- **Released prompts are pinned:** `prompts/released.json` holds each file's SHA-256. A test fails if a released file changes or disappears, or if a new one isn't added with `scripts/release_prompts.py`.
- **Handlers** live in `app/worker/tasks/`, one module per task. The first is `llm_check`, the sample task: it ran end to end through the queue on this laptop with `qwen3.5:4b` in 14 s, model load included.
- **Dependencies:**
  - `openai` 3.37 and `pyyaml` (D-062), with `types-pyyaml` as a dev type stub (like `types-python-dateutil`).
  - `openai` 3.x brings its own HTTP library, `httpx2`. The app uses it only through the SDK (`openai.DefaultAsyncHttpxClient`, `openai.Timeout`); the tests use its `MockTransport` to stand in for Ollama.

**D-071 — AI status in the app (P2-05)** · 2026-10-23 · accepted
- **The owner chose:**
  - when AI work is waiting but the laptop's AI is off, the pill says **"Synced · AI paused"**;
  - an AI action, with the laptop reachable but its AI off, says **"AI is off on the laptop"**. "Needs the laptop" stays for an offline laptop;
  - the AI queue row names the current job with **plain verbs**.
- **Only work that can run counts.** The worker announces itself every 15 s in `settings["worker"]`: last seen, and the kinds it has handlers for (and which use the LLM). It counts as stopped after 45 s of silence or when it says so on the way out. `/api/llm/status` counts only queued and running jobs of those kinds: working (can run now) and paused (no worker, or an LLM kind while Ollama is down). A kind without a handler (ingestion until P2-07) waits quietly, so the pill never says "Finding connections…" for work nothing will do.
- **Endpoints:**
  - `GET /api/llm/status` returns `ollama_reachable`, `worker_running`, `available`, `working`, `paused`, `current_job` and `parked`. The API checks Ollama's `/api/tags` itself, at most every 10 s.
  - `GET /api/jobs?status=&limit=` lists jobs newest first, without their input or output.

  Neither imports the worker or the LLM layer: the Ollama check moved to `app/services/ollama.py`, and the status lives in `app/services/ai_status.py`.
- **The app** (`lib/aiStatus.ts`) polls every 10 s while the laptop is reachable and the device is signed in, and asks at once when that becomes true. Waiting for the first poll left the pill unsure for 10 s, which the screenshot pass caught.
- **Two reasons, kept apart:**
  - `aiUnavailableReason`: "Needs the laptop" or "AI is off on the laptop", for AI actions only;
  - `laptopUnavailableReason`: "Needs the laptop", for sync, export, the display name and login.

  Stopping the AI changes nothing else, and a test proves it.
- **Settings' AI queue row:**
  - "Idle";
  - "{n} jobs · {label}", with the orbiting accent dot;
  - "Paused · Ollama isn't running on the laptop · {n} waiting", or "the worker isn't running";
  - "Off · …" when nothing waits;
  - "Paused while the laptop is offline", "Sign in to see it" and "Checking…".

  The paused and off lines and the labels are composed and flagged in DESIGN_REVIEW.
- **The pill's dot is a shared `StatusDot`**, also used by the row. **New dev state `?state=ai-paused`.**
- **Checked without stopping the owner's Ollama:** the API and worker ran against a dead Ollama port with one `llm_check` job queued. They showed "Synced · AI paused" and the paused row at 360 and 1280, light and dark, with Sync now, Save and Export still enabled. Restarted against the real Ollama, the waiting job ran on its first try and the row went back to "Idle".

**D-072 — Nodes, edges, the local graph and wikilinks (P2-06)** · 2026-10-23 · accepted
- **Wikilinks are derived on both sides with the same ids (the owner's choice).**
  - The laptop derives `mentions` edges on every save: REST, sync and later imports. The device derives the same ones when a note is saved offline (`lib/wikilinks.ts`), so Linked and the graph update at once.
  - The edge id is a UUIDv5 of (src, dst), and its times are the note's own save time, so the phone's copy and the laptop's are the same row: no duplicates, and no LWW conflicts. A test pushes both and checks for one row and no conflict.
  - `frontend/src/lib/wikilinks.cases.json` holds parsing, normalising and id cases that both test suites check.
- **Parsing:** `[[Title]]`, `[[Title|label]]` and `[[Title#Section]]`, ignoring code spans and fenced code. Titles compare after NFC, collapsed spacing and lower case.
- **Resolution:**
  - A link resolves to the oldest live page with that title (never the note itself, never an unkept radar paper).
  - Unresolved titles are kept in `metadata.unresolved_links`.
  - A new page, a rename or a delete relinks the notes that point (or pointed) at it.
  - Removing the text tombstones the edge; restoring it brings back the same row.
- **Mentions belong to the text:** neither the API nor a device can make or delete one by hand (except a device writing a derived one with its proper id). Hand-made links are `manual`.
- **Edge rules** (`services/edges.py`) are shared by REST and sync:
  - no self-links;
  - ends and type never change;
  - only the laptop suggests, Undo can put a suggestion back, and only suggestions are kept or dismissed;
  - keeping a kept link again changes nothing.
- **Every node type can be created.** Journal entries are private unless said otherwise. A node changes type only among note, idea, topic and person. Devices can't make anything `suggested`.
- **The local graph** (`services/graph.py`, SCREENS §4.2):
  - 1-hop order: up to 3 live suggestions, best score first (they take 12 o'clock); then kept links; then other links, newest first; then any further suggestions.
  - At most 12 labelled neighbours, then a "+n more" count. With `hops=2`, at most 16 second-hop nodes, reached through labelled linked neighbours only (not through suggestions), with their `via` ids.
  - Hidden: deleted and archived nodes, dismissed and expired suggestions, and unkept radar papers unless they're the centre's own suggestion.
  - Filters (`types`, `area_id`, `since`) apply to both hops and never hide the centre. The response lists every edge between the shown nodes.
- **On the device:** `lib/links.ts` keeps, dismisses and restores suggestions and links or unlinks by hand, all through the repository (offline, queued). `repo.putDerived` writes a derived row with its fixed id and times.
- **Open for P2-07:** `capture_metadata` still resets `processed` to false on every edit, even one that changes no text. Ingestion should own that flag.

**D-073 — Ingestion and link previews (P2-07)** · 2026-10-23 · accepted · details in ARCHITECTURE §6
- **The preview, both ways (the owner's choice):**
  - Ingestion fills a saved link's title, source, year and authors into its metadata.
  - The open capture sheet also asks `GET /api/links/preview` while the laptop is reachable: 500 ms after typing settles, a 6 s limit, cached for an hour.
  - Anything that fails gives an empty preview and the card keeps the shared title or address. Saving never waits for it.
- **Extracted text lives in a new server-only `extracts` table** (migration `0004`), not on the node, so articles never sync to the phone.
- **What's read:**
  - thoughts are their own text;
  - arXiv: the API, with the abstract as text, 3 s apart;
  - YouTube: oEmbed metadata only;
  - pages: trafilatura Markdown plus metadata;
  - plain text and Markdown as they are;
  - PDF links wait for P2-09 (`waiting_pdf`, still unprocessed).

  The fetched title replaces a link's title only when it had none (the URL); a title you gave is kept.
- **Safe fetching:** http(s) only. Every hop, redirects included, is resolved and refused unless the address is public, so a shared link can't reach the laptop's own services or the home network. There's a 5 MB cap (1 MB for previews) and a User-Agent with `RADAR_CONTACT_EMAIL` when it's set.
- **Outcomes:**
  - 404 and 410 are parked ("The page is gone (404).");
  - 401, 403 and other 4xx are parked ("The site didn't let Spark read it");
  - timeouts, 429 and 5xx are retried with the D-069 backoff;
  - an edit made while the page was read wins (the job ends "skipped: changed" and the edit's own job runs).
- **Idempotent:** reading again overwrites the extract and metadata and never touches the node's `updated_at`. Each capture gets one ingest job: the worker's sweep (at start, then hourly) queues only captures that never had one. That reads Phase 1's backlog once; parked and PDF links are left alone until edited.
- **`processed` is fixed:** only an edit to the body, address or type unprocesses a capture, and a new address drops the old page's metadata. Archiving or renaming no longer resets it.
- **Next stage:** text queues `chunk_node`, which waits for its handler in P2-08.
- **Checked for real** on a throwaway database: an idea, an arXiv paper ("Attention Is All You Need", 2017), a YouTube video, a Wikipedia article (67k characters), a dead page (parked, 404) and a PDF link (waiting). All six were found by the sweep and read once; a restart queued nothing more.
- **Dependency:** trafilatura 2.3.1 (D-062).

**D-074 — Chunker, summaries and embeddings (P2-08)** · 2026-10-23 · accepted · details in ARCHITECTURE §6
- **Three jobs:** `chunk_node` (no LLM) → `embed_node` (Ollama, priority 50) and, for more than one chunk, `summarise_node` (LLM, priority 100) → `embed_node` again for the summary. Ingestion queues `chunk_node` (D-073).
- **The chunker is a pure function** (`app/ingest/chunker.py`), tested on invariants:
  - nothing over 800 tokens, and nothing under 400 except the last chunk;
  - never mid-sentence;
  - every sentence once and in order, apart from the overlap;
  - overlap is whole sentences from the end of the chunk before, 40–120 tokens, never across a section;
  - plus heading paths, pages and stable output.

  Tokens are estimated at 4 characters each, as D-062 settled.
- **Chunk summaries are kept on their chunk** (migration `0005`, `chunks.summary`), so a 400-page PDF's summarising resumes after a restart instead of starting over. A changed text starts it over on the new chunks.
- **One bad chunk doesn't park a document:** each map step is retried once at once with the error (`generate_retrying`), then the job-level retry applies (D-069).
- **Summaries:** at most 3 sentences, at most 700 characters, checked with the chunker's own sentence splitter. Only documents longer than one chunk get a summary; a short note is its own. The summary is the `summary` chunk and `metadata.summary`.
- **Embeddings:** the model's document prefix (`app/llm/embeddings.py`, also used for queries in P2-10) plus the node's title for context. Chunks embedded with another model are redone. A link's chunks are its page text plus "Your note".
- **The AI queue labels** gain "Preparing a note", "Summarising" and "Indexing your notes" for the real job kinds.
- **Checked for real** on a throwaway database with the Wikipedia "Ion thruster" article (67k characters), through ingest → chunk → summarise → embed:
  - 31 chunks of 404–762 tokens (mean 570);
  - every chunk summarised and embedded, plus the summary chunk;
  - a faithful three-sentence document summary.
  
  Summarising took 22 minutes, about 41 s per chunk on `qwen3.5:4b`: slower than the benchmark's single prompt. A 400-page PDF would take about 4½ hours in the background.
- **Follow-up:** reference lists (a page's "References" or "External links") are chunked and summarised like the rest, and showed up in the document summary ("also includes a bibliography"). Consider skipping such sections before chunking.

**D-075 — PDFs and attachments (P2-09)** · 2026-10-23 · accepted · details in ARCHITECTURE §6
- **The owner chose:**
  - progress shows in Settings' AI queue row and is stored on the node (`metadata.reading`) for the note page; the pill keeps "Finding connections…";
  - `DATA_DIR` is its own folder (set in `.env`), and each export mirrors it into `EXPORT_DIR/attachments`;
  - a PDF over **30 pages** is big: its summaries run at **priority 200**;
  - the phone deletes its copy once the laptop confirms the upload.
- **pymupdf is pinned below 2.0** (owner's choice): 1.28 is one self-contained wheel; 2.0 pulls in onnxruntime, numpy and networkx for layout analysis Spark doesn't use. mypy treats it as untyped. **python-multipart isn't added:** the upload is the raw request body, streamed to disk.
- **Storage:** `DATA_DIR/attachments/<sha256>.pdf`, one file per content. An upload is written to `.incoming`, checked against its row's sha256 and size, then moved into place; a mismatch is refused (422) and nothing stays behind. Without `DATA_DIR` the laptop answers 503 and the phone keeps the file. A tombstoned attachment keeps its file.
- **A PDF file is a `source` node with no address** (`kind: pdf`), with its attachment row. A link stays a link and a file stays a file: an edit that adds or removes the address is refused. A file with neither a title nor a note is refused ("A PDF needs a title, such as its file name.").
- **"Also save the PDF" is `metadata.save_pdf`, the one metadata key a device sets** (sync used to ignore a node's metadata entirely). Changing it reads the link again. It defaults to on for arXiv papers and PDF links in the sheet; for links saved without it, a PDF link keeps its file and a paper doesn't download one.
- **Laptop downloads** (a PDF link, an arXiv paper's PDF) are capped at 50 MB, spaced 3 s apart for arXiv, and kept as an attachment with `origin_device = 'laptop'` and an id of uuid5(node / sha256). A paper whose PDF can't be had keeps its abstract and notes why (`ingest.pdf`).
- **Reading:** text blocks in reading order, each block's lines joined into a paragraph, hyphenated words joined. The `pdf` extract keeps empty pages, separated by form feeds, so page numbers stay true (migration `0006`). Under 20 characters a page on average is scanned (`needs_ocr`, parked); locked or broken is `unreadable`; over 50 MB is `too_big`; each is parked with its reason.
- **Uploads after sync:** the device's files wait in Dexie version 3 (`files`, which keeps the pull cursor). After each push and pull, the sync engine uploads a file once its row has left the outbox; it counts in "waiting to sync". 404 and 503 mean later; a refused file goes to "needs a look" and isn't retried. An upload queues `ingest_node` under its own dedupe key (`ingest_node:{id}:file`), because the usual key is taken while an ingest is running.
- **Long summaries work in slices** (found in the end-to-end check: one 40-page summary held the worker while a new capture waited). A handler may raise `Yield`: the job goes back to the queue at once, same row and priority, the attempt not counted. `summarise_node` yields after 2 minutes of its map step, having done at least one chunk, so priority 200 really means "after everything else".
- **The share target keeps the PDF's bytes** in Cache Storage, and the app moves them into the draft, so a PDF shared offline can be saved offline. The page count on the phone is read from the file when it says so plainly (a linearized PDF's `/N`, or its page objects), else only the size shows.
- **The sweep** also queues links left `waiting_pdf` before P2-09, and files that arrived but weren't read.
- **Checked for real** on a throwaway database through the built PWA: a 40-page PDF shared offline, saved, uploaded on reconnecting and chunked into 20 chunks with page locators; "Attention Is All You Need" with "Also save the PDF" downloaded its 2.2 MB PDF and was chunked by page.
- **Follow-up:** a paper's bibliography is chunked and summarised like the rest (D-074's follow-up applies to PDFs too).

**D-076 — Hybrid search and chat with notes (P2-10)** · 2026-10-26 · accepted · details in ARCHITECTURE §6
- **The owner chose:**
  - **search is a job**, like chat: embedding the query is a model call, and no request handler calls a model (CLAUDE.md). `GET /search?q=` from ROADMAP and the plan became `POST /api/search` + `GET /api/search/{job}`;
  - **the worker writes, the app polls:** the answer streams from Ollama into the job row about twice a second; the app polls once a second and shows it growing. No server-sent events;
  - **a composed "Ask your notes" panel on the Brain tab** (SCREENS has no chat screen) until the Brain graph (P2-15) gives it a home; flagged in DESIGN_REVIEW;
  - **a public eval corpus** drafted by Claude, on a throwaway database.
- **Both are interactive jobs** (priority 10). Asking the same thing while it's still queued or running returns the same job (dedupe on kind and input). The query is embedded with the model's query prefix and always treated as private.
- **Hybrid ranking:** full text and vector, 40 candidates each, merged by reciprocal rank fusion (k = 60), at most two chunks per note, live active nodes only (not archived, not unkept radar papers), vectors only from the current embedding model.
  - **Full text matches any of the question's words** (`plainto_tsquery` with its ANDs turned into ORs), ranked by `ts_rank_cd`. Requiring every word (`websearch_to_tsquery`) missed the passage that answers a plainly worded question: "What BLEU score did the Transformer reach…" against an abstract with no "reach". Found in the eval.
- **Chat:** up to five passages, numbered [1]…[n] with their page or section. A long chunk is cut to ~1,400 characters around the sentences sharing the most words with the question (the first 1,400 characters lost the answer in the eval). Prompt `chat_notes` v1 asks for two to five sentences, citations after every claim, and "Your notes don't say." only when no passage is about the question.
- **Validation:** the finished answer must cite passages that exist, or start with "Your notes don't say."; otherwise the partial text is cleared and the job retried once with the error. `grounded` is false for an answer that says the notes don't cover it, even if it then cites what they do cover. Nothing retrieved: that answer without a model call.
- **A waiting question goes first:** a running summary checks for a queued interactive job before each chunk and yields (D-075's `Yield`), so a question waits for one chunk at most.
- **The eval** (`docs/evals/chat_notes.json`, `backend/scripts/chat_eval.py`, which refuses to run unless the database ends in `_e2e`): 11 sources (seven Wikipedia articles, two arXiv papers, one with its PDF, an idea and a note) and 15 questions, one the notes don't cover. Final run on `qwen3.5:4b`: the right note among the passages 15 of 15; answered and cited correctly 14 of 15 (the miss says the notes don't give the propellant "most" gridded thrusters use, while citing xenon); median 51 s per answer. Journal entries aren't chunked yet (P2-17, P2-18), so none is in the set.
- **Follow-ups:** the model hedges on "most" or "first" questions (P2-24 compares models per task); bibliography chunks can be retrieved (D-074's follow-up); past questions aren't kept, only the last one for this visit.

**D-077 — Suggested links (P2-11)** · 2026-10-26 · accepted · details in ARCHITECTURE §8
- **The owner chose:**
  - the real-model check runs on a **throwaway database only**, with an eval corpus; the dev data gets suggestions from the worker's sweep once this is merged;
  - the quality signal is a **composed Settings sub-page**, "Suggestion quality" (`/settings/suggestions`), flagged in DESIGN_REVIEW;
  - a **server-only `link_suggestions` table** (migration `0007`) records every judged pair with its prompt version and model;
  - the **proposed defaults**: 10 candidates, one batched judge call, at most 3 suggestions per node, idea↔source ×1.25, journal entries skipped, a sweep for existing nodes.
- **When:** `embed_node` queues `link_suggest` (priority 100) once it has embedded something; the hourly sweep queues it for embedded nodes that never had one.
- **A pair is judged once, either way round,** and never if it has ever had an edge of any status. This is the "dismissed pair is never suggested again" rule (D-068), and it also saves model calls: a second run judges only new neighbours.
- **Keep/dismiss isn't counted on write.** `GET /api/links/stats` joins the verdicts with each edge's *current* status (kept, dismissed, faded, waiting, unlinked), per pair type, prompt version and model. A keep made offline arrives by sync and counts the same way, and Undo just changes the status back. That's why `set_status` gained no hook.
- **Fading needs no schedule** (D-064 gave the worker one): an untouched suggestion past `expires_at` is hidden where suggestions are read (`services/graph.py`, and `isLiveSuggestion` in `lib/links.ts` for the note page and the graph) and counted as faded. Nothing writes to it, so a faded pair is still never suggested again.
- **The judge** (`link_judge` v1) returns, per candidate: a reason, related, `relates_to` / `extends` / `contradicts`, and strong / some / weak. **`extends` points from the neighbour that builds on the node**: the model read "the numbered item builds on the first" whichever way the prompt put it, so the prompt says that and the edge follows.
- **Thresholds, tuned on the eval:** similarity ≥ 0.55, score (similarity × strength 1 / 0.75 / 0.4, ×1.25 idea↔source) ≥ **0.5**. At 0.4, two weak ones got through ("spaced repetition contradicts guitar practice", "Attention Is All You Need ↔ flashcards before bed"); 0.5 drops them and keeps every expected pair.
- **The eval** (`docs/evals/link_judge.json`, `backend/scripts/link_eval.py`, `_e2e` databases only): the chat-with-notes corpus plus six made-up ideas and notes, scored by topic group. On `qwen3.5:4b`: 17 suggestions, all within their topic group; all 9 expected pairs suggested; the judge agreed with the groups on 41 of 47 pairs; median 54 s per node (max 118 s). Results in `docs/evals/link_judge-results.md`.
- **Test hygiene:** the export test now points `DATA_DIR` at a temporary folder. It read the real one, so a PDF saved on this laptop would have failed it (the eval's download did). Evals that download PDFs must run with their own `DATA_DIR`.
- **Follow-ups:** reasons sometimes say "This item" despite the prompt (a v2 can fix it); page titles keep " - Wikipedia" (an ingestion quirk); a node re-embedded while its `link_suggest` is running isn't judged again until its next edit.

**D-078 — Research forms of ideas (P2-12)** · 2026-10-26 · accepted · details in ARCHITECTURE §8
- **The owner chose:**
  - the form lives in **`nodes.metadata.research_form`**, so it syncs and shows offline; a device may write it only as an edit (`written_by: "you"`), like `save_pdf` (D-075);
  - when Spark writes a new form, **its old queries are replaced**: a query that leaves the form is deactivated (kept, with its `last_run_at`), a new one added;
  - **a private idea's queries may go to the radar** (queries only, never the idea); its form is still written locally;
  - **subfields are free text**, not checked against arXiv's category codes.
- **Derived, never edited directly:** the `research_form` chunk and the active `radar_queries` mirror the form (`services/research_forms.apply`). They're rebuilt when Spark writes a form, when an edited form arrives by sync (in the same push, no model involved), and by `chunk_node`. An idea that becomes a note loses them; the form stays in its metadata.
- **When Spark writes one:** `chunk_node` queues `research_form` (priority 100) for an idea with text and no form, or whose text changed since Spark wrote its form (`source_sha`). The hourly sweep queues ideas that never had a job. **A form the person edited is never replaced automatically**; Regenerate (SCREENS §6.5) is P2-14's, with its Undo.
- **Validated:** 5–15 terms, 1–5 subfields, 2–3 queries of 2–12 words, no repeats; a form whose idea changed while the model wrote is dropped (the new text's own job runs).
- **On the device:** `lib/researchForm.ts` (`researchFormOf`, `editResearchForm`) for P2-14 and P2-15. An edit tidies blanks and repeats, keeps the rest of the metadata and is queued like any change.
- **The eval** (`docs/evals/research_form.json`, `backend/scripts/research_form_eval.py`, `_e2e` only): 8 casual ideas across space, physics and technology. On `qwen3.5:4b`: 8 of 8 forms valid; 32 of 32 expected terms used; all 24 queries found papers on arXiv; median 37 s per form. Results in `docs/evals/research_form-results.md`.
- **Follow-ups:** the model sometimes adds terms the idea doesn't say ("neodymium magnets", "electrodynamic tether"); the eval's any-word arXiv search is noisy (P2-13 decides how queries are really searched); P2-14 adds Regenerate and the form's display.

**D-079 — The research radar (P2-13)** · 2026-10-26 · accepted · details in ARCHITECTURE §8
- **The owner chose:**
  - **nightly at the first chance after 03:00**, like the export (D-056); the first run of a query looks back 30 days, later ones to its `last_run_at`;
  - **Semantic Scholar with or without a key:** 3 s apart without `SEMANTIC_SCHOLAR_API_KEY` (1 s with), and a 429 leaves it out for the rest of the run while arXiv carries on;
  - **a quiet feed:** 5 papers per query from each source, and at most **1 new match per idea per night**;
  - **a separate `radar_judge` prompt** that sees the idea and its research form, and a **"Check for papers now"** section in Settings (composed, flagged in DESIGN_REVIEW).
- **Matches need no table** (D-068): a suggested `source` node with `metadata.radar`, and a suggested edge paper → idea with the reason, fading after 30 days like any suggestion. One node per paper (uuid5 of its arXiv id, else DOI, else Semantic Scholar id), so the same paper from either source, or for a second idea, is reused; a paper you already saved is never suggested. Its abstract is its one content chunk.
- **A paper is judged against an idea once:** each verdict is a `link_suggestions` row (P2-11), which also puts radar matches on the "Suggestion quality" page under `radar_judge`. Dismissing a match therefore keeps that paper away from that idea for good.
- **Searching:** arXiv gets the query's words OR'd (stop words dropped), limited to the dates, by relevance; Semantic Scholar gets the query as it is. Only papers with an abstract are kept. The research-form chunk's similarity to the abstract (≥ 0.6) picks the best 5 per idea for the judge, which keeps the OR search's noise away from the model.
- **The schedule's memory** is `settings["radar"]` (`queued_at`, the last run's numbers), so a night that fails isn't asked for again every 5 minutes. A run where arXiv failed for every query is retried with the job backoff; a query that failed starts from the same date next time.
- **Fetching:** `ingest.fetch` takes extra headers (the API key) and raises `RateLimited` for a 429; `ingest.links.arxiv_fetch` is now public.
- **Found in the real run:** `embed_node` queued `link_suggest` for every radar paper (117 jobs in one night, each skipped at once). It now queues only for nodes that can have suggestions.
- **Checked for real** on a throwaway database (`backend/scripts/radar_eval.py`, `docs/evals/radar-results.md`): the 8 ideas of `docs/evals/research_form.json`, their forms, then one nightly run against the real arXiv and Semantic Scholar on `qwen3.5:4b`. 24 queries in 83 s (arXiv 3 s apart); 120 papers found, 109 kept as suggestions; 40 pairs judged, 15 related; 7 matches for 8 ideas, most on target (stellarator coil design, a primordial black hole review, cold atoms on a chip, Hall-thruster plume stability), a couple weaker; ~83 s of judging per idea. Semantic Scholar answered 429 at once without a key, so the run was arXiv only.
- **Follow-ups:** a Semantic Scholar key would add its papers; the OR search finds loosely related papers that the embedding has to filter; kept papers aren't ingested further (their PDF isn't fetched) until P2-16 decides.

**D-080 — The note / idea page (P2-14)** · 2026-10-26 · accepted · SCREENS §6
- **The owner chose:**
  - the page is **`/note/$noteId`**; until the graph (P2-15) it opens from wikilinks, Linked rows, "Ask your notes" citations and a composed **"Recent" list on Brain** (the 20 newest notes, ideas and sources);
  - **Regenerate is a synced request:** `metadata.research_form_requested`, a key a device may set like `save_pdf`. The laptop queues the `research_form` job when it arrives (even over the person's own form, since they asked) and drops the key when the new form is written. Undo within 5 s sets it back to false. Following SCREENS §6.5 the button needs the laptop and its AI ("Needs the laptop", "AI is off on the laptop");
  - **sources open on the same page:** site · year · authors, "Open ↗", the summary, then the person's note;
  - **`react-markdown` 10.1.0** (D-062), without `remark-gfm`; raw HTML is never rendered and images show as their alt text (nothing loads from the network).
- **Read and written on the device:** the page reads Dexie only (`useLiveQuery`), so reading, editing, linking, unlinking, keeping and dismissing all work offline and queue for sync. Every write goes through the repository and then `afterNodeSaved`, so `[[link]]` mentions stay in step exactly as on the laptop (D-072). A body edit marks the node unprocessed so the laptop reads it again.
- **Wikilinks:** `withWikilinkHrefs` turns `[[Title]]`, `[[Title|label]]` and `[[Title#Section]]` outside code into `wikilink:` links for the renderer; `titleMap` resolves them by D-072's rule (the oldest live node with that title, never the page itself or an unkept radar paper). Resolved: ink, dotted underline. Unresolved: muted, dashed, "No page yet. Tap to create it", and a tap makes the note and opens it in Edit (D-066).
- **Edit mode:** the body as a plain text area in the journal type, saved debounced 1 s, on blur and on leaving; `[[` lists up to 6 matching titles (prefix matches first) with keyboard and tap.
- **Linked · n:** both directions, one row per node, grouped by type; "mentioned in the text" (this page's [[link]]) or "mentions this" (a backlink). Hand-made and kept links can be unlinked with Undo; mentions belong to the text. "Link to…" links by hand from a sheet that searches the titles on the device.
- **Suggested · n** shows live suggested links only to notes already in the brain. **Research matches are left to the feed (P2-16):** keeping one also brings the paper in, and a device can't make a node suggested again, so its Undo belongs with the feed's design.
- **The ⋯ menu** is a sheet: Rename, Change type (note, idea, topic, person; D-072), Move to area, Delete (a tombstone with Undo, no confirm). Each change offers Undo.
- **Small additions:** a `type-page` utility (Fraunces 28/1.12, SCREENS §6.2) in `design-system.md` and `app.css`; `NodeShape` for the six node shapes; the Brain tab owns `/note` (so a note page sits under Brain, SCREENS §6.2 item 8).
- **Checked in a browser** against a throwaway database seeded with an idea (Spark's research form, [[links]] resolved and not), notes, a paper, a journal entry and a suggested link: reading, the research form, edit mode with `[[` completion, the ⋯ sheet, Keep and Unlink while offline (queued: the body, the kept link, the unlinked edge), and a tap on an unresolved link making the note. Screenshots at 360 and 1280, light and dark, every dev state.
- **Follow-ups:** journal entries will want their own tab (P2-17); research matches on the idea page come with the feed (P2-16); Regenerate's Undo only works before the request syncs.

**D-081 — The Brain graph (P2-15)** · 2026-10-27 · accepted · SCREENS §4, D-065, D-066
- **The owner chose:**
  - **sigma 3.0.3** (4.0 was three weeks old and still patching), **graphology 0.26.0** and **graphology-communities-louvain 2.0.2**, with **no `@sigma/*` add-ons**: the shape and dash programs are our own WebGL;
  - **a device-side twin** of the local graph: `lib/graph.ts` mirrors `services/graph.py` and both are tested on the shared `lib/graph.cases.json` (12 cases), so the graph draws from Dexie and keep / dismiss work offline (SCREENS §0, §4.9). The device leaves research matches (unkept radar papers) to the feed, as the note page does (D-080);
  - **"Ask your notes" lives in the Brain's search**, and **"Recent" is gone:** the search lists the newest notes while its field is empty, and "Ask your notes: “…”" asks what was typed;
  - **the canvas mockups** ("Brain — mobile, suggested link", "Brain — desktop", in `design/mockups/`) are what the screenshots were matched against.
- **Rendering:** one node program draws the six shapes as distance fields from the 24-unit icons (`NodeShape.tsx`), outlined and filled with paper, dashed for a suggestion, with the selected node's 64/48 ring; one edge program draws lines with a dash that closes (Keep animates it from dashed to solid). Sigma's own labels are off: **labels are a DOM layer of real buttons** (≥ 44 × 44 with the label, "{Type}: {title}", `aria-pressed` on the selected node), which is also the keyboard and screen-reader layer (roving tabindex in ring order, arrows, Enter, `o`, `k`, `d`, Esc). Graph coordinates are CSS pixels; sizes scale with zoom.
- **Layout, from the mockups where SCREENS leaves room:** every label sits below its node (the suggestion's between it and the centre, on a lighter backing); the ring has one slot more than nodes and leaves the one nearest 6 o'clock free for the centre's label; the type order starts at the slot just left of the suggestions (topic at 10 o'clock, the suggestion at 12, the paper at 2); the ring uses the top of SCREENS' range (120 / 230 px); a 2-hop node reached through two neighbours sits between them, 60–90 px from each; the nudge also keeps faint nodes off labels. A journal entry is labelled "Journal · 14 Oct", a paper "Title · arXiv" (and the year on desktop).
- **Everything:** Louvain (seeded, so stable) over kept and hand-made links; clusters packed on a spiral, biggest first; labelled by their most-linked topic, else their most-linked node, unlabelled under 3 members; unlinked nodes share a "Not linked yet" group. Labels wait for a hover, focus or zoom past 1.5×.
- **Page:** `/brain?node=…&view=everything`; the last selected node and the filters are remembered per device. Phones: a non-modal sheet (Peek 120, Default 326, Full 90%), a pan drops it to Peek, and the centre sits in the space above it. Desktop (≥ 1024): the toolbar across the top, a 360–380 px right panel, the legend, and a floating suggestion card beside a hovered or focused dashed line. The canvas is lazy-loaded (108 kB) and precached.
- **Small changes elsewhere:** `keepWithUndo` / `dismissWithUndo` in `features/note/actions.ts`; the suggestion card's caption and Keep in the accent and the research form's "written by Spark" title with the companion mark (as in the mockups); a `search` icon; `ScreenHeader`'s `compact`; the shell lets `/brain` fill the main area.
- **Follow-ups:** Area is a multi-select on the device but one area on the laptop's API (the API isn't used by the app); the "+n more" ring opens to 24 within ~40 elements; the Research chip comes with the feed (P2-16).

**D-082 — The research matches feed (P2-16)** · 2026-10-27 · accepted · SCREENS §5, D-079
- **The owner chose:**
  - **Undo of Keep always works:** sync lets a device set a node back to `suggested` when it's a radar paper (`source` with `metadata.radar`), so "Added to your brain · Undo" puts the paper and its match back even after the keep has synced; every other node still can't become a suggestion (`check_status`, tested);
  - **the feed is `/brain/research`**, under the Brain tab;
  - **"New" is every undecided match** (suggested and not faded); nothing marks a match as seen, so the chip's count drops only on Keep or Dismiss;
  - **no mockup:** built from SCREENS §5 and flagged in DESIGN_REVIEW.
- **On the device** (`lib/research.ts`): a match is the radar's edge between a radar paper and a live idea, read from Dexie, so the list, Keep (edge `kept`, node `active`) and Dismiss (edge `dismissed`) work offline with Undo. Faded suggestions are left out; Kept shows kept matches (solid, their titles open the paper's page).
- **Defaults:** Open ↗ opens the paper's URL (radar papers aren't downloaded, D-079), disabled with "Needs a connection" when the device has none; matches stay in the feed only (the graph and the idea page still skip unkept radar papers, D-080, D-081).
- **The caption** says when the radar last looked ("checked overnight", "checked 2 h ago", "not checked yet"); the last run is remembered on the device, so offline it reads "Last checked 14 Oct · new matches when the laptop's back".
- **The chip** "Research · n new" (or "Research") is dashed accent while something new waits: in the phone's title row and before the pill on desktop.

**D-083 — The journal: list and editor (P2-17)** · 2026-10-27 · accepted · SCREENS §9.1–9.2, D-030, D-066
- **The owner chose:**
  - **the note editor, in the journal's voice:** the same text area as the note page (saved debounced 1 s and on leaving, `[[` completion), in Fraunces 20/1.65 with an accent caret; Enter continues a "- ", "* " or "1. " list and ends it on an empty item; `#` and `*text*` stay plain Markdown;
  - **titles from the date:** "Morning / Afternoon / Evening / Night, 14 Oct", from when the entry was started;
  - **"Always dark in Journal" covers the Journal tab** (the list and the editor), switching back when you leave; the switch is in Settings → Appearance, per device, on by default;
  - **no Think with me or Distill yet:** the bottom bar says only "{n} words · saved"; P2-19 and P2-20 add their buttons and the list's prompt, and the rows' "Not distilled" meta waits for Distill too.
- **On the device:** entries are `journal_entry` nodes created with `private: true` (the laptop defaults the same), written to Dexie first, so writing works offline and syncs later. Routes `/journal` and `/journal/$entryId`; the editor hides the phone's tab bar. The list groups by week ("This week", "Last week", then month names, with the year when it's another year), rows of date · time and the first two lines.
- **On the laptop:** journal entries join ingestion (`CAPTURE_TYPES`): chunked, summarised when long and embedded, always on the local model (the private guard). They're still never suggested as links (D-077). This is what P2-18's imports need too.
- **Theme:** `forceTheme` in `lib/theme.ts` holds a theme over the person's choice (and over a system change) until it's released.
- **Composed:** the empty state ("Nothing written yet." / "A calm place to think out loud…" / Write), the placeholder "Write what's on your mind.", the capture "+" beside Write on phones (SCREENS §3.1), "This entry isn't here any more."

**D-084 — Importing journal files (P2-18)** · 2026-10-27 · accepted · D-075, D-083, D-077
- **The owner chose:**
  - **both ways in:** `POST /api/ingest/journal-import` does the work, Settings → Journal has "Import journal files" (a file picker, any device), and the laptop has `just import-journal <folder> [--dry-run]`, which calls the same service directly;
  - **no special parsing for the old journals:** the owner will type them up, so one file is one entry;
  - **re-import updates:** the id is a uuid5 of the file name and the day; a changed file updates the entry and it's read again, an unchanged one is left alone, never a duplicate;
  - **titles from the date:** "14 Mar 2024", or "Evening, 14 Mar 2024" when the time is known.
- **Dates**, in order: the file name (`2024-03-14…`, with an optional time `2024-03-14 21-40`), a first line that is only a date (`# 14 March 2024`, `14/03/2024, 21:40`; day first; it needs a written year, and it's dropped from the text), or the file's modified time. No time known: noon, laptop time, and the app shows the day without a time (`metadata.imported.time`). Dates outside this year show their year in the Journal.
- **The request:** one file a request as the raw body (like D-075's uploads, no multipart), up to 2 MB; `filename`, `modified` and `dry_run` in the query. UTF-8 (with or without a BOM), else Windows-1252.
- **What it makes:** a private `journal_entry`, unprocessed, its `ingest_node` queued, so it's chunked and embedded on the local model (D-083). No `[[link]]` edges and never suggested as links (D-077): imports reach the graph only through Distill. Deleted in Spark: skipped on re-import. Skipped with a reason: other file types, no date, nothing written.
- **Later, handwriting:** text comes from a reader per file type (`READERS` in `app/ingest/journal.py`). An OCR reader for pages written on an iPad (the owner's plan) is one more entry there that returns text; dating, ids and the import don't change. `TODO(phase-N)` marks it.
- **Composed:** the Settings section ("Journal", the caption, the result line "Imported 2 entries · 1 already here · 1 skipped", the skipped files' reasons).

**D-085 — Think with me (P2-19)** · 2026-10-27 · accepted · SCREENS §9.1–9.3, D-066, D-070, D-076, D-083
- **The owner chose:**
  - **one job a question:** `think_question` (interactive, priority 10) gets the entry as it was when the session began and this session's questions and answers (an empty answer is a skip), and asks one short, open question. It streams into the job row (D-076) and the app polls `GET /api/journal/think/{job_id}`; nothing holds the worker while you think;
  - **answers saved as you go, a section a session:** each answer is written into the entry when it's sent (Dexie first, `saveBody`), under a `## Thinking · HH:MM` heading the session adds with its first answer; questions in italics, answers plain; a skip writes nothing;
  - **the offer to pause without Distill:** after every 5 questions, "That's a good place to pause." with Keep going and Done; P2-20 adds Distill and "Want to distill this?";
  - **the list's prompt now:** "Something on your mind? I can ask the questions." + Think with me starts a new entry in Think with me (`?think=1`); hidden while the laptop is offline (D-066).
- **The question:** prompt `think_question/v1` (temperature 0.6, 60 tokens): warm and curious, never advice, praise, judgement or summary; one sentence ending in "?". It's validated (`ThinkQuestion`: one question mark, at the end, 5–220 characters; quotes and a "Question:" label are tidied away) and retried once with the error (D-069). Only the last 2,400 characters of the entry are sent, to keep prompt reading short (D-067). An empty entry gets the opener "What’s on your mind?" without the model.
- **Private:** journal entries are always private, so the route is always local (`route(private=True)`); a test routes the task externally in settings and checks it still runs on the laptop's model. No companion-facts block yet: there are no confirmed companion facts until the memory work of a later phase.
- **Offline and slow AI:** the editor's Think with me button and the toggle are disabled with "Needs the laptop" (or "AI is off on the laptop"). Inside a session, answers still save; the next question waits ("Needs the laptop · the next question waits") and is asked when the AI is back. While it's being written, an accent "…" line, then the question growing; the answer box never locks.
- **Real speed (qwen3.5:4b, this laptop):** the first question of a session ~25 s (the first words at ~26 s on the phone), the next ones 9–12 s.
- **Composed:** the toggle's place (a row under the back link, beside the sync pill), the bar's "Skip" label while the answer is empty, "Spark couldn’t think of a question just now." + Try again, the quote (the last line written, muted Fraunces 19 over a hairline).

**D-086 — Distill to brain (P2-20)** · 2026-10-27 · accepted · SCREENS §9.1, §9.3–9.4, D-023, D-066, D-077, D-082, D-085
- **The owner chose:**
  - **one path, suggested nodes:** Distill always records a synced `distill_requested` event (online it syncs at once, and the open sheet syncs every 3 s until the answer arrives). The `distill_journal` job writes each proposal as a suggested note or idea linked to the entry, like the radar's papers (D-082), so Keep, Edit and Drop work offline;
  - **note or idea**, Spark picks and Edit can change it;
  - **kept proposals aren't private:** they join the brain like any note (link suggestions, the radar, search); the request itself is private (the entry), so it runs on the local model;
  - **links from the entry's closest items:** the latest 2,000 characters of the entry are embedded, up to 8 live notes, ideas, papers and topics at similarity ≥ 0.45 are offered, and each proposal links to at most 2.
- **The job:** prompt `distill_journal/v1` (JSON, temperature 0.3) returns 0–5 proposals; validated (`Distillation`: a title of 2–80 characters, one sentence of 8–240 characters on one line, distinct titles, links only among the items offered) and retried once with the error. Titles already proposed from the entry are listed so a second Distill doesn't repeat them. An answered request (the entry's `metadata.distill.event_id`) or a deleted entry is skipped. Only short proposals enter the graph; the entry's text never does, and the entry stays out of link suggestions (D-077).
- **The device:** `lib/distill.ts` reads the state (`pending` while a request is newer than the entry's answer; proposals; kept), and keeps (with edits; links removed in Edit are dismissed), drops, and restores with Undo ("Kept {n} · Undo", "Dropped · Undo"). The sync rule that only the laptop suggests now lets a device put back a Distill proposal too (`resuggestable`). The `distill_requested` event is accepted with a journal entry's `node_id` and nothing else.
- **Screens:** the bar's Distill (offline "Distill when the laptop’s back" and a toast; Think with me then shows only in the toggle); a dashed panel on the entry ("Two things worth keeping from this morning." + Review, or "Reading this entry for things worth keeping…" / "I’ll distill this when the laptop’s back."); the sheet per SCREENS §9.4; Think with me's pause now offers "Want to distill this?" with Distill, Keep going and Done; rows read "{n} notes kept", "Thought it through with Spark" or "Not distilled".
- **Real speed (qwen3.5:4b, this laptop):** proposals 27–28 s after the request reached the laptop, online or after reconnecting.
- **Composed:** the banner on the entry and its Review button, the Edit form (Keep it as Note/Idea, Title, In a line, link chips to remove), "Done. What you kept is in your brain now." once every card is decided, Done kept beside Distill and Keep going at the pause.

**D-087 — Quick-log mapping and "Link it to these?" (P2-21)** · 2026-10-27 · accepted · SCREENS §2.5, §3 "Quick log", §3.5, DATA_MODEL "Events", D-028, D-055, D-056
- **The owner chose:**
  - **the laptop writes proposed events** (as DATA_MODEL says): `map_quick_log` writes `metric_log` events with `payload.status = 'proposed'` and `payload.source_quick_log`; **Confirm** on the device makes it `confirmed` (an edit of the same row, so it's logged once), **Not quite** tombstones it; both offline, with Undo;
  - **the quick log's tracker's metrics, else any; up to 3 values** (one per metric);
  - **chips now, the paper card later:** "Link it to these?" shows up to 3 related ideas, topics or papers; the "Matches your idea" card for a shared paper is a follow-up;
  - **Confirm or Not quite** on the Today card.
- **The job:** prompt `map_quick_log/v1` (JSON, temperature 0) gets the metrics numbered ("Guitar · Practice [duration in minutes]", choices listed) and the text; at most 3 `{metric, value}`. Each value is converted (minutes → seconds, true/false → 1/0) and checked by `events.check_value`, the same check as any log; a value that doesn't fit, or a metric not offered, is retried once with the error (D-069). Quick logs are personal: always the local model. No metrics or no text: no model call.
- **Today:** under the companion note, up to 3 cards (dashed accent): "From your quick log: “…”" and "Guitar · 30 min?" ("Guitar · How it went · 4 of 5?" when the tracker has several metrics), Confirm / Not quite. Toasts "Logged · Undo", "Dropped · Undo". Today, history, stats and the export already skipped proposed logs (Phase 1 prepared for this).
- **"Link it to these?"** (`lib/related.ts`): for a Thought after an 800 ms pause and 12 characters, and for a Link with a shared title at once; only while the laptop is reachable (absent offline, no placeholder). It's the laptop's search job (`POST /api/search`, polled every 400 ms); the first 3 distinct ideas, topics and papers. A tapped chip turns solid and is kept in the draft (`links`); on Save each becomes a manual `relates_to` edge, and the save's Undo removes them too. The sheet never waits.
- **Real speed (qwen3.5:4b, this laptop):** the mapping takes ~10 s once the worker gets to it; chips appear ~1–6 s after typing pauses.

**D-088 — Spark's tracker sketch (P2-22)** · 2026-10-27 · accepted · SCREENS §2.6, §7.1–7.4, D-005, D-025, D-026, D-027, D-052
- **The owner chose:**
  - **an interactive job, the sketch kept on the device:** **Sketch it** queues `sketch_trackers` (`POST /api/trackers/propose`) and the device remembers the job (`localStorage` `spark.sketch`); Track polls it every 2 s while open, so you can leave and come back to "A first sketch is ready. Open". Nothing reaches the tracking tables until **Keep**;
  - **everything Track can make, capped:** existing areas reused when the name matches (their Levels setting shown), every cadence, every metric type with its options (unit, scale end words, choices) and an optional aim; at most 6 trackers with 1–4 metrics each;
  - **editing as SCREENS §7.2:** the Levels switch per area, the cadence chip and tracker name (the tracker sheet), metric rows (the metric editor, any type, no versions), "+ Add metric / tracker / area", Remove in each sheet, Start over (keeps your text), and **Keep these {n} trackers**; an edited tracker turns solid;
  - **entry points:** Track's first run (the describe field, Sketch it, Build it myself, and "Or start with a simple daily check-in", which replaces D-052's copy), Today's empty state ("Describe it" → Track), and "Describe new trackers" beside "+ Add area" (`/track/sketch`).
- **The job:** prompt `sketch_trackers/v1` (JSON, temperature 0.2, a worked example) gets the sentence and the existing area names; the answer (`Drafted`: flat fields per metric, `days` required) is checked with the same rules as a hand-made tracker (`tracking_rules.check_cadence`, `check_metric_config`) and retried once with the error, then stored as the tables hold it (durations in seconds, scale words as `labels`, an aim as `target`). Always the local model. Nothing is written.
- **Keep** creates the areas, trackers and metrics in one Dexie transaction through the repository (client ids, synced later), and goes to Today with "Trackers ready · Undo". **Undo** tombstones them (children first), puts back a changed Levels setting, and restores the sketch so it can be changed and kept again.
- **The sheets** (`AreaSheet`, `TrackerSheet`, `MetricSheet`) gained a draft mode: they hand their fields back instead of saving, with Remove instead of Archive and no reordering or versions.
- **Real speed (qwen3.5:4b, this laptop):** 38–59 s a sketch. With the first prompt the model left out the weekdays for "days" twice and the job was parked; the worked example and a required `days` fixed it (the failure shows "Spark couldn’t sketch that just now. Try again, or build it yourself.").

**D-089 — Today's companion note from the model (P2-23)** · 2026-10-27 · accepted · SCREENS §2.2, D-034, ARCHITECTURE §9
- **The owner chose:**
  - **API + cached on the device:** Today asks `POST /api/companion/note {day}` when it opens and after each sync (while the laptop's AI can run). The laptop answers at once when its note still stands, or queues `companion_note` and the device polls. The device keeps the day's note (`meta` `today.companion_note`), so it shows offline; with none, the canned line (D-034). The welcome-back line after 3+ days away still comes first. No schema change: the laptop keeps the note in `settings` (`companion_note`);
  - **rewritten when the facts change, at most every 2 hours;**
  - **logs, tasks and the brain; no private text:** the facts (`services/companion.facts`, SQL) are, for the device's day in laptop time: each tracker with something this week, with today's and yesterday's values as people say them ("30 min", "7 h", "4 of 5", "done") and its days with something this week; tasks finished today (titles) and yesterday (a count); notes, ideas and papers added this week; journal entries this week (a count). Only what happened: no gaps, no targets. Never journal or quick-log text, text-metric values, or anything private; proposed logs (D-087) and deleted ones don't count;
  - **retry once, then the canned line:** a failed note is remembered for the same day and facts for 2 hours, so the model isn't asked again on every open.
- **The guard** (`companion.check_note`): one or two sentences, under 180 characters; no guilt or pressure words (missed, behind, streak, only, failed, should, must, didn't, forgot, late, catch up, yet, so far, soon, need to, try to, get back, logged, lower, worse, less, dropped, …); every number in it, digits or words ("forty-five"), must be one of the facts' numbers. Numbers come from SQL; the model only narrates.
- **The prompt** (`companion_note/v1`, temperature 0.6) gets the facts as plain lines ("Today: Guitar 30 min. Yesterday: Sleep 7 h. Days with something this week, per tracker: …"), so today and yesterday can't be mixed up. Concrete examples in the prompt were copied into notes, so it describes the voice instead. Always the local model.
- **A week on the real model** (`scripts/companion_eval.py` → `docs/evals/companion-notes.md`): seven notes, 11–26 s each, all kind and specific, none guilty. Two put this week's added idea on the wrong day. In the browser the guard parked a note ending "so far" twice and Today kept its canned line, as intended.

**D-090 — Model evals per task; `gemma4:e4b` becomes the default, the radar judge stays on `qwen3.5:4b` (P2-24)** · 2026-10-31 · accepted · D-061, D-067, D-069, ARCHITECTURE §7
- **The owner chose:** one harness in `backend/tests/evals/` (the old sets move to `tests/evals/corpus/`, their e2e scripts kept); Claude drafts the inputs for the owner to approve; tiered runs (`qwen3.5:4b` on every full set, the challengers on every third case, then the full set where a challenger wasn't behind); automatic properties plus a blind sample the owner ticks; routes decided from the automatic results now, ticks added later.
- **The harness** (`tests/evals/harness.py`, `tasks.py`): a case is the handler's prompt variables, built with the handler's own helpers, plus what a good answer looks like. `run_case` asks a model exactly as the worker does (the released prompt, schema, temperature, token budget, one retry with the error) and checks the answer with the handler's own validators, then the task's properties. Keep = valid and every property true. No database: link candidates, chat passages, chunks and radar papers were frozen once from a throwaway database (`scripts/eval.py freeze`), so every model reads the same inputs. Ten tasks, 30–37 cases each; `llm_check` is a health check and `summary_reduce` follows `chunk_summary`. `scripts/eval.py run` is resumable (`docs/evals/runs/*.jsonl`); `report` scores stored answers again with the current properties, so a fairer check needs no model calls.
- **Results** (`docs/evals/models.md`; keep-rate on the full set, median seconds):

  | Task | `qwen3.5:4b` | `gemma4:e4b` | `llama3.1:8b` (subset) |
  | --- | --- | --- | --- |
  | distill_journal | 21/30, 18 s | **27/30**, 17 s | 6/10 |
  | think_question | 27/30, 6 s | **30/30**, 6 s | 8/10 |
  | sketch_trackers | 22/30, 19 s | **24/30**, 5 s | 7/10 |
  | chunk_summary | 28/33, 36 s | **32/33**, 29 s | 8/11 |
  | research_form | 29/30, 40 s | **30/30**, 22 s | 9/10 |
  | map_quick_log | 28/30, 10 s | 29/30, 8 s | 4/10 |
  | companion_note | 29/30, 10 s | 28/30 (all valid), 10 s | 9/10 |
  | link_judge (subset of 10) | 9/10, 54 s | 9/10, 39 s | 9/10 |
  | chat_notes (subset of 11) | 10/11, 42 s | 10/11, 37 s | 9/11 |
  | radar_judge (subset of 13) | **7/13**, 65 s | 4/13, 57 s | 4/13 |

  `llama3.1:8b` never led, so it ran no full sets.
- **Routes:** `LLM_MODEL=gemma4:e4b`; `LLM_ROUTES={"radar_judge": {"model": "qwen3.5:4b"}}` (it runs at night, so the one model swap costs nothing). This reverses D-067's default: the evals found the gain D-067 hadn't measured. The cost is memory: `gemma4:e4b` commits ~7.7 GB while loaded (with it loaded and Docker off, 1.9 GB of RAM was free); Ollama unloads it after 5 idle minutes. Worth watching during the Phase 1 gate.
- **What the models still get wrong** (follow-ups): chat hedges ("Your notes don't say…, though…") when the passage answers; the radar judge (both models) often picks a loosely related paper on a quiet night; sketches name metrics by their type ("Duration") or use one-day "days" for "weekly"; quick logs invent a duration ("read a bit" → 30 min); summaries of bibliography chunks describe themselves ("This section lists references", follow-up 1).
- **Sets:** drafted by Claude for the owner to approve, as before. The link set labels by topic group (neighbouring groups count as related, which is lenient); the radar papers were labelled by Claude from titles and abstracts.

**D-091 — The Phase 2 screenshot pass and audit (P2-25)** · 2026-10-31 · accepted · D-057, D-066
- **The owner chose:** screenshots and audit first, the real-phone checklist last and together; shoot only the gaps and the screens later tickets changed (each ticket's own shots stand); fix the audit's must-fix items, and list the rest in DESIGN_REVIEW.
- **Screenshots** (`artifacts/screens/p2-25/`, 44 at 360×800 and 1280×800, light and dark): "Synced · AI paused" on Today, the journal list, an entry, Think with me, the Distill sheet, the tracker sketch and Settings (no ticket after P2-17 had shot it), and Settings, the Brain, the note page and the research feed as they stand now. Seeded on a throwaway database, as before.
- **The audit** (the `web-design-guidelines` list from vercel-labs/web-interface-guidelines, as in D-057; a code sweep plus a DOM probe of every Phase 2 page at 360 px for headings, names, tap targets and overflow). Fixed:
  - the journal entry page (and Think with me) had no `h1`: the date in the top bar, which is the entry's title (D-083), is now the page's heading, styled as before;
  - Today's tracker panels jumped from `h1` to `h3`: they're `h2` now;
  - **a note's title showed twice:** a capture's title is its first line, so the note page repeated it at the top of the body. Reading now leaves out a first line that only repeats the title (`bodyWithoutTitle` in `lib/notes.ts`); Edit and the stored text keep it (the owner's choice).
- **Already passing:** labels on every Phase 2 field, names on icon buttons, live regions on the AI answers (Think with me, Ask your notes, the sketch, Distill) and Undo toasts, `overscroll-behavior: contain` in the Brain's sheet and the shared Sheet, a tap alternative to dragging the Brain's sheet, Journal's forced dark carrying `color-scheme` and `theme-color`, no `transition: all`, no clickable divs, `Intl` dates. Deliberate: the writing surfaces show focus with the accent caret instead of a ring (P2-17, P2-19); `autoFocus` only after a tap that asks to type.
- **Left for review** (DESIGN_REVIEW): a "{n} waiting" meta on journal rows with proposals, announcing quick-log cards that arrive after a sync, tabular figures on Suggestion quality, and the Describe field's placeholder colour.
- **The phone checklist** (`SETUP_PHONE.md` §5 F–J, 2026-12-01): the owner ran it on the phone and reports it all working. The laptop-side database checks were skipped at the owner's request. Found along the way: a new capture (the offline PDF) is hard to find, because Brain opens on the newest idea and P2-15 removed "Recent", so an unlinked source shows only through Brain's search or Everything. Left as a follow-up and a DESIGN_REVIEW question. Also, `tailscale serve` had lost its config and needed `tailscale serve --bg 8000` again.

## Phase 3 decisions (answers to PHASE_3_PLAN's questions, 2026-12-22)

**D-092 — The Phase 1 and Phase 2 gates passed** · 2026-12-22 · accepted · D-060
The owner confirmed both gates passed: 14 of 14 days logged for Phase 1, and for Phase 2, 50+ notes, a research match found useful, and more suggested links kept than dismissed. Phase 3 starts. Unlike Phase 2 (D-060), nothing is built ahead of the Phase 3 gate.

**D-093 — Weekly adjust lives on the goal page in Phase 3** · 2026-12-22 · accepted · SCREENS §10.4, §11.4
SCREENS offers Weekly adjust at the end of the weekly review, but that review is Phase 4, and the Phase 3 gate needs an adjust.
- In Phase 3, Weekly adjust opens from the goal's page (SCREENS allows this), and Today's companion note links to it on Sundays.
- It asks "hours free next week" itself.
- Phase 4's review adds the link from its last step.

**D-094 — Hours: per goal, plus a week total across goals** · 2026-12-22 · accepted · PRODUCT §4 (fit check)
- Each goal asks the hours you can give it.
- Once, Spark also asks "hours a week for all goals", editable in Settings.
- "Fits your week" checks a plan against its goal's hours, and adds a line when all active goals together pass the week total.
- With the calendar connected, the week total is the free window minus busy time (D-097, D-098).

**D-095 — Fit check: trim once automatically, then offer [Trim it]** · 2026-12-22 · accepted · reconciles PRODUCT §4.3 with SCREENS §10.3
PRODUCT says a plan that doesn't fit goes back to the LLM before the person sees it; SCREENS shows an over-budget plan with [Trim it]. Both hold:
- the worker asks once for a lighter plan before showing anything;
- if the plan still doesn't fit, or the person's own edits push it over, the over-budget state and [Trim it] appear.

**D-096 — Later weeks run on recurring work; adjust proposes the next week's one-offs** · 2026-12-22 · accepted
- Weekly targets become recurring tasks (an `rrule`) or targets on existing metrics, and keep running on their own.
- One-off actions are made for the first week.
- Each Weekly adjust proposes the next week's one-offs (keep / change / skip).
- A goal never stalls because an adjust was skipped.

**D-097 — Google Calendar syncs both ways, in Phase 3** · 2026-12-22 · accepted · the owner's idea; extends PRODUCT ("everything local") and the privacy non-negotiable
The owner wants Spark to know how the week's hours really look. Spark uses the Google Calendar API, through OAuth with the owner's own Google Cloud client (type "Desktop app").
- **Reading:** events from the calendars the owner picks show on Today (read only) and count as busy time for the fit check and the goal prompts (as numbers).
- **Writing:** a Spark task with a date and a start time becomes an event in a calendar named **Spark**, and changes in Google come back.
- **What leaves the laptop:** only a task's title, date, time, length and recurrence. Never its notes, never node, journal or other private content. One function builds every outgoing event, and a test guards it.
- **Where it runs:** the refresh token stays on the laptop (server-only settings, never synced or exported), and the laptop's worker does all syncing. The phone never talks to Google, so capture still works offline.
- **Dependencies:** none new. OAuth and the API are plain `httpx`; recurrence uses `python-dateutil` and `rrule`.

**D-098 — Phase 3 defaults** · 2026-12-22 · proposed (stand unless the owner changes them) · PHASE_3_PLAN "Defaults to confirm"
- **(a) A plan is nodes.**
  - A plan is a `goal` node, plus `milestone` and `target` nodes linked to it with `part_of` edges, each carrying `plan_version`.
  - The LLM's proposal is suggested nodes, as Distill's are.
  - Start runs on the device through the repository layer, so a hand-written plan can start offline; the laptop checks the result as it does any sync.
  - An adjust that changes the plan bumps `plan_version` and archives the replaced targets.
- **(b) Metrics.** A plan sets targets only on existing metrics and never creates trackers. A metric's earlier target is restored when the goal pauses or finishes.
- **(c) Hours.** Done and planned hours come from SQL (task `est_minutes`, plus logged durations capped at the target); the LLM narrates them.
- **(d) Free hours.** A free window (asked once) minus calendar events inside it.
- **(e) Reuse.** An existing open task with the same intent is linked, not duplicated; the plan job sees open tasks' titles and ids only.
- **(f) Design defaults.** At most 6 companion questions; finishing shows the summit drawing and "That's done."; pausing needs no reason (DESIGN_REVIEW §A).
- **(g) Task times.** `tasks.start_time` (optional); a timed task's length is `est_minutes`, with a default of 30 min in the calendar.
- **(h) Calendar sync rules.**
  - Conflicts are last-write-wins on Google's `updated` time against the task's `updated_at`.
  - Deleting a Spark event in Google unschedules the task; it never deletes it.
  - An event added to the Spark calendar in Google stays an event.
  - Events are read from 7 days back to 8 weeks ahead, expanded.

**D-099 — The Phase 3 schema as built (P3-01)** · 2026-12-22 · accepted · D-097, D-098
- **Migration `0008_phase3_schema`:**
  - on `tasks`: `start_time` and the server-owned `calendar`, with a check that a time needs a day;
  - `calendar_events`, syncable, with the `server_seq` trigger;
  - `calendar_sync`, server-only.
- **Pulled-only tables.** Sync's table list gained a flag for tables only the laptop writes. A device's push to `calendar_events` is refused before anything else is checked, tombstones included, with "Only the laptop writes calendar_events; devices pull them". Pull serves them like any other table. On the device, `PULL_TABLES` is the synced tables plus `calendar_events`. The repository layer's types only take the writable ones, so app code can't queue a calendar event.
- **A task's time** is a time of day to the minute, without a time zone. It's refused without a `due_date` or `rrule`, and the database checks the same rule. Recurrence stays day-level: the time is a column, not `BYHOUR`. Clearing a timed task's day means clearing its time in the same edit.
- **`tasks.calendar`** joins `SERVER_OWNED_FIELDS`: a device that echoes or invents it is ignored, and the laptop's value stays.
- **Calendar event ids** are uuid5 of (calendar, event, occurrence start) in a fixed namespace, so reading the same occurrence again updates it. An event is either timed (`starts_at`, `ends_at`) or all-day (`start_date`, `end_date` exclusive), never both; the database enforces that and the order of the two ends.
- **Goal metadata.**
  - The timeframe is `weeks` (1–104) rather than DATA_MODEL's `timeframe`, because "Week 2 of 13" counts weeks.
  - A goal can't be both finished and paused.
  - A target is either an action (`rrule` while proposed, `task_id` once started) or a metric target (`metric_id`, `target`, `previous_target`), never a mix.
  - The models ignore the general metadata keys (`processed`, `unresolved_links`).
  - They're defined but not used yet. Sync still ignores device metadata beyond its allow-list, so P3-02 widens that allow-list for plan nodes.
- **The device store** is at version 4 (a `calendar_events` table). The pull cursor isn't reset, because the laptop has no events before P3-11.

**D-100 — Goal plans as built (P3-02)** · 2026-12-22 · accepted · D-098a, D-098b
- **A pure plan engine, written twice.** `services/goals.py` and `lib/goals.ts` take plain rows and return the writes (`Op`s: table, id, create or not, the columns). Nothing reads the database inside them. `scripts/goal_cases.py` writes `goals.cases.json` from the Python side; both languages must match it, and a test fails when the file is out of date. States after a step (started, paused) are made by applying that step's ops, so the inputs can't be hand-written wrong.
- **Derived ids:** a target's task, the plan events and the `part_of` edges are uuid5s in their own namespace. Starting twice is a no-op, and the device and the laptop make the same rows.
- **A third target kind, `once`:** a one-off action with an optional `due_date` (else the start day), or an existing open task the plan reuses, which is linked (`goal_id`), not copied. P3-01's model had only `action` and `metric`; SCREENS §10.3's "This week's actions" needed it.
- **Started is `starts_on`, not the status.** A hand-written plan is `active` from the start, because a device can't create `suggested` nodes. `suggested` stays the laptop's proposal.
- **Recurring task length:** the target's minutes a week over its days a week, rounded half up (90 min on Mon/Wed/Fri is 30 min each). Plan actions repeat daily or weekly only, with an optional `INTERVAL` and `BYDAY`.
- **Pause** archives the recurring tasks and puts each metric's earlier target back. **Resume** reopens them, sets the targets again (remembering whatever target the metric had meanwhile), and starts anything an adjust added while paused. **Finish** archives the goal; a paused goal has already let go.
- **Adjust** (for P3-09) is the next `plan_version`:
  - targets left out are archived; on a running goal they stop, and a plan-made one-off task that's still open is archived too;
  - targets listed by id keep their kind and take edits (`est_minutes`, `rrule`, `due_date`, `target`, `milestone_id`, title), which reach their task or metric at once;
  - new ids are new targets.
- **Applied on the device in one transaction** (`repo.applyOps`), so a plan starts whole or not at all, offline. The laptop accepts it through sync:
  - plan node metadata is validated whole by the goal models (other types still ignore unknown keys);
  - `plan_committed` and `plan_adjusted` events must point at a goal and carry only `{plan_version}`.
- **Not built yet:** the server-side writer for the laptop's proposals (P3-05 uses `goals.build(..., status="suggested")`); screens (P3-06 to P3-09).

**D-101 — Goal numbers as built (P3-03)** · 2026-12-22 · accepted · D-094, D-098c
- **The week total is a server setting.** "Hours a week for all goals" is `settings["goal_week_minutes"]` (minutes; absent until it's been asked). It's cached on the device like the display name (D-030), so the plan screen's fit works offline, and it's edited in Settings → Goals while the laptop is reachable. *Why the laptop:* the worker needs the number for `GET /goals/{id}/fit` and the goal prompts, and from P3-11 the laptop computes the total from the calendar. A value kept only on a device would never reach either.
- **Written twice, checked against one case file.** `app/stats/goals.py` reads with SQL and combines in Python; `lib/goalStats.ts` reads Dexie. `goalStats.cases.json` comes from `scripts/goal_stats_cases.py`: P3-02's engine builds, starts, pauses and finishes the plans, so the rows are real ones. The expected numbers are written by hand (the SQL side needs a database to compute them). Both tests run in UTC, and a test fails when the file is out of date.
- **A plan's hours a week** (the fit, and SCREENS §10.3's "Every week" total) are its recurring actions plus its `at_least` metric targets. One-off actions and `at_most` metric targets aren't in it: a limit isn't time given.
- **A week** runs Monday to Sunday in the laptop's time zone (the device's own on the phone). It counts the goal's days from `starts_on` through the day it was paused or finished. That day counts too, so work done before pausing isn't lost. Only the current plan version counts. A resumed goal counts its paused days again, because pauses aren't kept as history.
  - **Recurring action:** its task's occurrences on those days at the task's minutes each; done when a `task_done` event names the occurrence.
  - **One-off:** its whole minutes in the week of its task's `due_date` (else the target's, else the start day); done when the task is done.
  - **Metric target:** its minutes a week, prorated by the days counted. A day's value is its latest log, as on Today. Done is the logged duration capped at the target (per day, or per week prorated), or for a number metric the share of the target reached; never more than planned.
- **"Week 2 of 13 · 3 of 5 this week":** the things are occurrences, one-offs, and a metric target's days (`per: day`) or its week (`per: week`). Past the timeframe it reads "Week 15 · …"; a week with nothing planned is "Week 3 of 8"; before the start there's no line.
- **Fit:** the plan's minutes against its goal's (`over_minutes`). Then this plan plus every running goal (started, not paused or finished) against the week total (`all_goals_over_minutes`, null until the total is asked). Plus the week's busy calendar minutes: timed busy events clipped to the week, while all-day and free events don't count. The free window and "free = window − busy" come with P3-11.
- **`GET /api/goals/{id}/fit?week=`** returns `{fit, week}` for the worker's prompts; `week` is any day in the week (default today, laptop time).
- **Defaults the owner may change:** the pause day counting; a daily metric target counting each day as a thing; limits carrying no hours.

**D-102 — The goal conversation as built (P3-04)** · 2026-12-22 · accepted · D-085, D-094, D-098f; the owner chose the draft goal node
- **A goal being talked through is a draft goal node** (the owner's choice): `metadata.draft: true` with the conversation in `metadata.clarify` (`{turns: [{question, asks, replies, answer}], done}`, at most 6 turns). While it's a draft, `outcome`, `weeks` and `weekly_minutes` may be missing (`GoalMeta`, on both sides). A draft can't start (`goal.draft` from `validate`), and it isn't in the graph, on either side, or in link suggestions. When the conversation is done, the device fills the fields, sets the outcome as the title, and turns `draft` off. Nothing is started; P3-05 proposes the plan.
- **The device writes the conversation, the laptop only asks** (as Think with me, D-085). `POST /api/goals/clarify {goal_id, turns}` queues a `goal_clarify` job at priority 10, and the app polls `GET /api/goals/clarify/{job_id}`. The laptop never writes the draft, so sync can't drop a turn. Device helpers are in `lib/goalClarify.ts`; the screen is P3-06.
- **The first question needs no model:** "What would you like to be true in three months?" (SCREENS §10.2).
- **Each later turn is schema-constrained JSON, streamed** (a new `client.chat_json_stream`), so the question shows as it's written. It holds `known` (outcome, why, weeks, weekly and all-goals minutes, area), `done`, and `asks` / `question` / `replies`. It's always the local model.
- **Checked in code, not trusted to the model:**
  - one question ending in "?";
  - never a topic already asked, even if skipped (a skip means "I'd rather not say");
  - never something it already knows;
  - the week total (D-094) only while it's unset;
  - the replies to the weekly-hours and week-total questions are fixed ("3–5 h / 6–8 h / 10 or more"; "6 h / 10 h / 15 or more"), and a tapped reply sets the minutes itself: 240, 420, 600 (the middle of each) and 360, 600, 900;
  - a week total is kept only when they answered that question.
- **The conversation never stalls on the model.** A broken rule is sent back once with the reason. On the last try, or when the model says it's done while something required was never asked, the code asks a fixed question for the next missing topic (timeframe, weekly hours, the week total; then why).
- **After 6 questions it's done.** Whatever's missing gets a default marked `assumed`: the outcome from their first answer, 13 weeks, 240 min a week. Why may stay empty.
- **The real-model check** (`scripts/goal_clarify_check.py`, five scripted people on `spark_e2e`; `docs/evals/goal_clarify-results.md`) passes 5 of 5 on gemma4:e4b at about 12 s a turn. Getting there took three runs:
  - The first run passed 2 of 5. The model re-asked a skipped "why" five times and asked about hours it had been told, which parked two conversations. It missed a timeframe and hours given in the first answer, and it gave the week-total question the per-goal reply chips.
  - The prompt now gets today's date, an "already asked / not asked yet" list and stronger reading instructions; the code fallbacks above were added at the same time.
  - The second run showed the model inventing a week total, which is now dropped.

**D-103 — Plan proposals as built (P3-05)** · 2026-12-22 · accepted · D-095, D-098a, D-098e; the owner chose the retry threshold
- **Asked for, not automatic.** `POST /api/goals/{id}/plan {trim}` queues a `plan_goal` job at priority 10, and the app polls `GET /api/goals/plan/{job_id}`. A whole goal that hasn't started yet gets a plan; a draft or a started goal gets 409. The goal must have synced first: one that isn't on the laptop gets 404, so the device syncs, then asks (`lib/goalPlan.ts` `askPlan`).
- **The model sees labels, never ids.** Open one-off tasks (up to 30) are `T1…` and live number or duration metrics are `M1…`.
  - A goal is offered its own area's metrics, or all of them when it has no area. In the first real-model run, a career goal got a "Words written" target from Writing.
  - A label that wasn't offered fails validation and is sent back once with the error. Then the plan engine's own checks (`goals.build`) run. An invented id can't reach the database.
- **What the model gives, and what code works out:**
  - 2–4 milestones, spread evenly over the goal's weeks from today;
  - `actions`: days and `minutes_each`, which code turns into the repeat rule and the minutes a week. The model read "minutes a week" as each session's length;
  - `metric_targets`: every field is required (label, value, per, direction, minutes a week), so the model can't leave one out. A duration's value comes in minutes and is stored in seconds;
  - the first week's one-off actions, each of which may reuse an open task, linked under the task's own name;
  - a label the model copied into a title is dropped.
- **The fit (D-095):** the plan's hours a week (P3-03's `plan_minutes`) against the goal's own hours.
  - **More than 10% over** (the owner's choice) gets **one** more try at once with "fit everything in {n} a week or less". The lighter of the two plans is kept.
  - The week total across goals doesn't trigger a retry; P3-07's panel shows that line (D-094).
  - `over_budget` means more than the goal's hours, with no slack, so the panel offers Trim it even for a little over.
- **Trim it** is the same job with `trim`. The model gets the proposal as it stands, including the person's edits (an edited suggested node stays suggested, as sync already allowed), plus the budget line.
- **Saving** is done by `services/goal_proposals.py`:
  - the current version's unstarted milestones and targets are archived;
  - the new ones are written as suggested nodes with `part_of` edges, with ids derived from the job;
  - the goal gets `metadata.proposal` (`job_id`, `at`, `planned_minutes`, `trim`, `trimmed`, `over_budget`). That key is server-owned, like Distill's note on an entry, and the goal's `updated_at` stays the person's. The device can tell when a proposal has arrived (`arrived(goal, jobId)`).
- `goals.start` already makes a mix of an active goal and suggested nodes active, so starting a proposal on the device needs nothing new.
- **Always the local model** (a goal is personal). Private goals are left out of the other goals the model sees.
- **The real-model check** (`scripts/plan_goal_check.py`, on `spark_e2e`; `docs/evals/plan_goal-results.md`) passes **7 of 7** on gemma4:e4b. It covers P3-04's five goals and the career goal with a tight week (45 min). That tight plan is then edited by hand to 135 min and Trim it brings it to 30. A plan takes 30–70 s, and about 2 min with the automatic retry.
  - The first run parked 2 of 6, on metric targets missing a field. The schema now splits actions from metric targets.
  - The second run planned far too little (30 of 240 min for the 5 km run) and attached an off-topic metric. That's where `minutes_each` and the area filter came from.
  - Plans now use about a third to three quarters of the hours given. That's on the light side, which the prompt allows ("small and doable").

**D-104 — The goal guide as built (P3-06)** · 2026-12-22 · accepted · SCREENS §10.2, D-102, D-103; the owner chose what Change does
- **Where it lives:** `/goals/$goalId/guide`, full screen with no tab bar. + New goal on Goals starts a draft (`startDraftGoal`) and opens it. The header shows "Goals" (back), "Step n of 4 · {the goal's title}" and the 4-segment bar (3 px, ink for done, `--line` for to come). The footer has the answer bar ("Or type your answer…", Send or Skip) and the caption "You can change everything before the plan starts."
- **Step 1** is the conversation (P3-04), with turns styled like Think with me and quick replies as 44 px chips under the open question. Typing always works, and sending empty skips. A finished conversation turns the draft into a whole goal (`finishDraft`) and saves the week total to Settings when it was asked.
  - Before each ask, the screen reads the stored conversation, because the live view can trail a write by a render. The first walk-through asked with the last question still open and got a 422.
- **Steps 2 and 3** are the proposal (P3-05).
  - A whole goal without a proposal asks for one: `askPlan` syncs first. When the job finishes, the app pulls every 2 s until the suggested nodes arrive.
  - Step 2 shows "Here's how the months could go." with the milestones. Step 3 shows "And each week: about {planned} of the {hours} you have for it." with Every week and This week's actions. Both use dashed accent panels, and each has "Looks right" / "Change".
  - Tapping a line opens an edit sheet (`PlanLineSheet`): a milestone's words, an action's minutes each and days, a metric target's amount, or a one-off's length. The line stays suggested.
  - Which steps have been passed is kept in `sessionStorage`. Coming back to an unstarted plan starts at step 2 again.
- **Change** (the owner's choice): the companion asks "What would you change?". Whatever is typed, at step 2 or 3, goes to Spark as a note with the plan as it stands. The new `plan_goal` **v2** prompt has a "What they'd like changed" line, plus a rule to change exactly that and keep the rest; `POST /goals/{id}/plan` takes `note`. The new proposal replaces the old one, and the note stays under its own step.
- **Step 4** is the plan screen (`/goals/$goalId`). P3-06 shows it read-only; P3-07 builds the real one.
- **Waiting** is the companion's "…" line, and the question streams in as it's written. **Laptop away:** "Needs the laptop" plus **Write a plan yourself**, which opens the plan screen. **AI off:** "AI is off on the laptop". With a proposal already there, Change is off and its reason is shown.
- **A unit mix-up caught in code (P3-05's checks):** a duration metric target that counts toward the week can't ask for more than three times its own `minutes_a_week`. The walk-through got 7200 (seconds) for "2 h a week", and the model is now sent back once with "a duration's value is in minutes".
- **The real-model check** adds Change ("No practice on Fridays or weekends…" on the guitar plan). It still passes 8 of 8, and the Fridays and weekends were gone. The end-to-end walk on `spark_e2e`: four questions, a plan, Change, both steps, and the plan page. The screenshots are in `artifacts/screens/p3-06/`.
- **Goals** is no longer "Coming in a later phase". It's a composed list (+ New goal; each goal with "Still talking it through", "Plan not started" or "Under way"), so conversations can be picked up again until P3-08 builds the real list.

**D-105 — The plan screen as built (P3-07)** · 2026-12-22 · accepted · SCREENS §10.2–10.3, D-094, D-095, D-104
- **Where it lives:** `/goals/$goalId`, with the tab bar. The guide's step 4 lands here, and so does **Write a plan yourself**.
  - The caption is "Area · {weeks} weeks · {first month}–{last month}", then the outcome as the title.
  - Before Start, **Change the goal or its hours** opens a sheet with the outcome, weeks and hours a week.
- **Fits your week** (a `--surface` panel) says P3-03's numbers (`goalFit`, on the device and offline).
  - It reads "{planned} of {available} hours", with a 10 px bar (an outline in `line-strong`, ink for what's planned). The slack caption reads "Leaves {an hour / n hours / n minutes} of slack, based on the hours you gave." or "Uses all the hours you gave."
  - **Over budget,** the fill stops at the end. The caption, in the companion's colour, says "About {n} more than you have. Want me to trim it?", with **Trim it** as a dashed suggestion chip (`askPlan(trim)`); it needs the laptop, and when the laptop is away its reason shows under the chip. While Spark works, the companion's "…" line shows. Once a plan has started, the caption drops the question.
  - **All goals together** (D-094): one more caption, only when every running goal plus this plan passes the week total: "With your other goals, that's about {n} more than the {week} you have for goals each week."
  - No red, no warning icon.
- **Sections** come from the guide's `PlanSections`.
  - A proposal's panels are dashed accent. Lines written by hand are the person's own, so their panels are plain `--surface` even before Start (blue stays the companion's).
  - Before Start, every line opens its sheet. **Remove** takes a line out with a toast and Undo (no dialog). Each section ends with "Add a milestone", "Add something weekly" or "Add something for this week".
  - A milestone takes one of the goal's months, as chips; its period is that month clipped to the goal's span.
  - Once started, the panels are solid and read-only. Changing a running plan is Weekly adjust (P3-09).
- **Write a plan yourself:**
  - A draft goal (the conversation never finished) first asks for the outcome, the weeks (13 by default) and the hours a week (4). That makes it whole (`saveGoalFields`) and clears those fields from `assumed`.
  - The empty plan comes next, and lines are added one at a time (`addLine`: an `active` node of the plan's version plus its `part_of` link). Removing one tombstones the node and its links, and Undo restores both.
  - All of it works offline. `addLine` is device only; the laptop never writes a single line, and it checks each row when it syncs.
- **Footer:** **Change something** opens the guide at step 3 with "What would you change?" already asked (`?change=1`). **Start this plan** (`startGoal`, offline) shows the toast "Plan started", and the panels turn solid. It needs at least one weekly or this-week line; until then the caption reads "Add something weekly or for this week to start."
- **Start puts this week's actions on Today:** a one-off linked to an existing open task with no date and no repeat gets the plan's day (its target's `due_date`, else today). A date the person gave it stays. This changed in `services/goals.py` and `lib/goals.ts` together, with a new shared case.
- **The graph:** a started goal shows with its milestones. `milestone` is a brain type, drawn with the goal's diamond and filed under the Goals filter. A plan's targets stay out of the graph, even around their goal (they're Today's tasks); the side panel still lists them as links.
- **A sync fix found on the way:** when the database refused a change to a row that had already arrived earlier in the same batch, rolling back the savepoint expired that row. The links pass after the batch then read it and failed the whole push with a 500. Push now reloads expired rows before that work, and the safe wrappers log ids read beforehand. There's a test (`test_sync.py`). A device's outbox sends a row once per batch, so phones weren't hitting it.

**D-106 — The goals list and goal page as built (P3-08)** · 2026-12-22 · accepted · SCREENS §10.1, §10.4, D-098f, D-101, D-105
- **One address per goal (the owner's choice):** `/goals/$goalId` is the plan screen (P3-07) until Start and the goal page after it, so links from Today and Brain keep working. A draft still opens the guide.
- **The list** (More → Goals): goals being worked on first, in the order they were made, then a quiet **Finished** heading, newest first (the owner's choice).
  - A running goal's line is P3-03's `weekStats(...).line` from Dexie ("Week 2 of 13 · 2 of 5 this week"), so it matches the laptop and works offline.
  - Other lines: "Still talking it through", "Plan not started", "Paused", "Finished in {month}". A goal archived some other way (not finished) isn't listed.
  - A row with actions has ⋯ in place of the chevron.
- **The ⋯ menu** is a sheet titled with the goal, like the note page's (D-080). It holds Pause or Resume and Finish once started, and Delete for a draft (follow-up 5). An unstarted plan and a finished goal have no menu.
  - Pause and Resume ask nothing. Their toasts, "Paused" and "Resumed", carry Undo.
  - Delete tombstones the draft and its links (`deleteDraftGoal`), with the toast "Deleted" and Undo.
- **Finish** (the owner's choice: the drawing, then Undo) opens a sheet with the goal's name, "That's done." and the summit drawing: the key frames' planet, moon and shrubs with the boulder at rest on the summit, built from the loader's geometry, no figure, no motion. No confetti.
  - The sheet covers the toast, so it carries its own **Undo**. Closing it leaves the toast "Finished" with Undo.
- **Undo is device only** (`undoOf`, `applyWithUndo` in `lib/goals.ts`). Before applying a change it reads the values of the fields it will set, and Undo writes them back in reverse. A row the change created gets a tombstone. The laptop sees ordinary later edits, so no Python twin is needed; a test pushes pause, resume, finish and Undo one batch at a time. `pauseGoal`, `resumeGoal` and `finishGoal` now return their undo.
- **The goal page** (not designed; composed and flagged):
  - The caption and title as on the plan screen, ⋯ in the top bar. A paused goal says "Paused. Resume it whenever you like."; a finished one "Finished in {month}. That's done."
  - **Why it matters** (the goal's `why`), and the outcome when it differs from the title.
  - **This week** (a `--surface` panel): "Week n of N", "{planned} h planned · about {done} h done" (SCREENS §10.4's words), a 10 px bar (outline: planned; ink: done) and "{done} of {n} this week". Paused all week, only "Paused, so nothing's counted this week." shows. A finished goal has no week panel.
  - **Adjust this week** is disabled until P3-09, with "Weekly adjust arrives with the next update." (the owner's choice).
  - The plan's lines, solid and read-only (`PlanSections`). Its one-offs are headed "First week's actions", and one that's done says "done".
  - **See it in Brain** (`/brain?node=`), left out once finished, because Brain hides archived nodes.
- The plan screen lost its "Started…" read-only footer, since a started plan now shows the goal page.

**D-107 — Weekly adjust as built (P3-09)** · 2026-12-23 · accepted · SCREENS §10.4, §15, D-093, D-096, D-105, D-106
- **The week is this one, Monday to Sunday (the owner's choice):** on Sunday the whole week, earlier the week so far. "Next week" starts the coming Monday. It opens at `/goals/$goalId/adjust` from the goal page's **Adjust this week** (until the goal is finished) and, on Sundays, from Today's companion note.
- **Sundays use the device's own day**, as Today does (follow-up 4), not the laptop's time zone that PHASE_3_PLAN names. For one person they're the same clock. One goal gives one link, "Your goals' week is ready to look at"; several give the line and a link per goal. Running goals only; never a badge or a count.
- **Planned and done** comes from SQL: `stats.week` now lists each target's planned and done (`items`), with a twin in `goalStats.ts`, so the device draws it offline. An item is done (an ink circle with a check), partly done ("2 of 3" on the right) or not started (an outline circle). No crosses, no strikethrough.
- **Carry over is for one-offs only (the owner's choice).** A recurring action repeats anyway. A carried one-off moves to next Monday in the new version.
- **`adjust_note`** narrates the week and proposes 0–3 one-offs for next week (the owner's choice: one job, not two). Code checks every answer:
  - no guilt words (the companion's list), and no counting of what didn't happen ("0 of", "none of", "zero"). With nothing done, the totals aren't sent at all;
  - every number in the note is one of the week's facts or the goal's own words (the model once turned a quiet week's planned hours into hours done);
  - a one-off already in the plan, even reworded, or over two hours, is left out, not sent back. The real model kept proposing them when told, and a second refusal would lose the note too;
  - an open task named without its label is linked, so it isn't made twice. Only the person's own open tasks are offered, never the goal's.
- **`lighten_week`**, when the hours free are fewer than the plan's. The model gives the lighter week's *shape* (fewer days, shorter sessions, a smaller amount), and code does the sums. A shape still over the free minutes is scaled down evenly in 5-minute steps, never under 5 minutes; only a week that can't fit even then is sent back. Nothing weekly is dropped. A metric target given only a value or only minutes gets the other in proportion.
- **Hours free next week** default to the goal's own hours, capped by what the hours a week for all goals leave after the other running goals (P3-03's numbers; the calendar joins in P3-11). A stepper in half hours. The lighter-week card shows only below the weekly plan's hours, asks after 700 ms of no stepping, and remembers its job per hours free for the session.
- **Use the lighter week writes a new plan version that is kept (the owner's choice).** Each changed target remembers its `full` shape (`metadata.full`: minutes, and `rrule` or `target`; kept from the first lighter week). When there's room again, **Back to the full plan** restores it with no AI, and "Keep it lighter" is the other choice.
- **Nothing changes without a tap:** the choices stay on screen until **Set up next week**, which writes the next version on the device (offline included), with the toast "Next week is set" and Undo. With nothing chosen the button is off and the caption says the plan keeps going as it is.
- **Offline**, the note and the lighter-week card wait with a line saying so. Planned and done, Carry over, adding one-offs and Set up next week all work.
- Real-model check: `scripts/adjust_check.py`, 6 of 6 on `gemma4:e4b` (`docs/evals/adjust-results.md`). Both prompts are released.

**D-108 — Google Calendar connect as built (P3-10)** · 2026-12-25 · accepted · D-097, D-098h, PHASE_3_PLAN P3-10
- **The OAuth app stays in Testing (the owner's choice).** Publishing to Production asks for a homepage, a privacy policy and domains. In Testing, Google ends the sign-in after 7 days for the calendar scope, so Spark expects it: a refresh Google refuses (`invalid_grant`) parks the connection as `needs_reconnect`, and Settings says "Google needs you to reconnect. Calendar sync waits until then." with **Reconnect**, never as an error. Considered and set aside: an API key (public calendars only) and a service account (no expiry, but it needs `cryptography` and changes D-097's flow).
- **The token lives in its own table, `google_auth` (the owner's choice), not `settings["google_calendar"]`.** The nightly `pg_dump` runs with `--exclude-table-data google_auth`, so no backup in EXPORT_DIR holds a token that can edit the owner's calendars. A database restored from a backup asks for Connect again. Never synced, never exported.
- **Connect** is Google's flow for installed apps, with no library: PKCE (S256), a single-use `state` kept in the API process for 10 minutes, `access_type=offline` and `prompt=consent` (a refresh token every time, reconnects included), and the `calendar` scope only.
  - Google comes back to the API's own loopback address, `http://127.0.0.1:{API_PORT}/api/calendar/callback`, which a Desktop app client accepts with nothing registered. The callback is public; only the `state` Spark gave out lets it in. It then goes on to Settings with `?calendar=connected`, `denied`, `no_scope` (the box left unticked), `unreachable` or `failed`, shown once as a toast.
  - **Laptop only:** Connect is refused unless the page it returns to is on 127.0.0.1 or localhost, because Google can only come back there. On the phone, Settings says "Connect from Spark in the laptop's browser."
- **Calendars:** Settings asks the laptop for the list, fresh from Google when it can be reached (`GET /calendar/calendars`). Every calendar the account sees is a `calendar_sync` row, and none is read until switched on. The account's address is the primary calendar's id, so no extra scope is needed.
- **Spark's own calendar** is the one the account *owns* named "Spark", else Spark makes it on Connect, sending only its name. It isn't a read choice: P3-12 writes timed tasks there and reads its changes back.
- **Google out of reach** is remembered as a problem ("Can't reach Google · will retry"), never a disconnect. A 401 from the Calendar API refreshes the access token once.
- **Disconnect** revokes the token at Google and deletes it and the calendar rows on the laptop. Offline, it forgets anyway; Google's own account page can remove Spark too. There's no Undo, because a revoked token can't come back; Connect is the way back.
- `docs/SETUP_CALENDAR.md` has the console steps, Connect, the weekly Reconnect, and what each Settings line means.

**D-109 — A calendar grid, and plans placed at real times** · 2026-12-25 · accepted · D-097, D-098a, D-098c, D-098d, PHASE_3_PLAN P3-13, P3-14
- **The owner's request:** a plan's time should be visible in a full calendar grid, not only as untimed tasks on Today. Considered and set aside: Today only (the plan as it stood) and a read-only week agenda (a list, not a grid).
- **Two new Phase 3 tickets**, after calendar write (P3-12): **P3-13 Time slots** places a plan's weekly actions and one-offs in the free window around calendar events and other goals, and **P3-14 The calendar grid** shows the week (laptop) or the day (phone) with Google's events and Spark's timed tasks, moving Spark's own by drag or a sheet. Model evals become P3-15 and the phone pass P3-16.
- **Placement is code, never the LLM** (D-098c): one function, on the device because Start is (D-098a), with a Python twin. What doesn't fit stays untimed; nothing is over-booked.
- **Nothing new leaves the laptop:** a slot is a task's date, time, length and recurrence, which D-097 already allows to go to Google.
- **The grid needs a design first:** no spec covers it, so P3-14 waits for a Claude Design mockup or the owner's answers in DESIGN_REVIEW C. No new dependency (CSS grid, pointer events, `rrule`).

**D-110 — The calendar grid: the owner's answers** · 2026-12-25 · accepted · D-109, DESIGN_REVIEW C, SCREENS §1
- **A fifth tab, Calendar.** It joins the bottom tabs on the phone and the rail on desktop. This changes SCREENS' tab set; P3-14 updates SCREENS.md with it.
- **The phone opens on today** (one day as a time grid), with a choice to see the whole week. The laptop shows the week.
- **Colours are chosen by the owner.** Each goal (and each read calendar) can be given a colour by hand. The choices must come from a palette added to `design-system.md` as tokens, light and dark: no red, and no blue (the companion's), per CLAUDE.md. P3-14 proposes the palette for the owner to approve before using it.
- **Moving a recurring task asks "This one" or "Every week".** "This one" needs a per-occurrence exception on the task's recurrence, a data-model change that P3-14 adds (migration and DATA_MODEL together).
- Still proposed, standing unless the owner changes them: the whole day scrolled to now, tap an empty slot to add a task there, and "See it in your week" on the plan screen.

**D-111 — Calendar read as built (P3-11)** · 2026-12-25 · accepted · D-097, D-098d, D-098i, D-108, PHASE_3_PLAN P3-11
- **The worker reads, not a job.** The worker's loop reads Google every 10 minutes while connected (like the nightly radar's check, no scheduler and no job rows: a job every 10 minutes would fill the AI queue). **Sync calendar now** in Settings reads in the request (Google, not the LLM, so it's allowed), and choosing a calendar reads at once. An advisory lock keeps the two from reading together. Expired sign-ins and Google out of reach are remembered for Settings and never stop the worker.
- **Full and incremental reads:** a full read (7 days back to 8 weeks ahead, the laptop's zone, `singleEvents`) the first time, after a 410, and once a day so the window moves on (a sync token can't carry a time window); in between, only the changes. Each full read of the day also refreshes the calendar list, so a calendar gone from the account stops being read.
- **Rows:** found again by Google's event id, so a moved occurrence keeps its row; a new row's id is the uuid5 of (calendar, event, original start). Cancelled events, a cancelled series (all its instances), events moved out of the window, and calendars switched off or gone are tombstoned; an unchanged event isn't rewritten. Events Spark's own tasks wrote (`spark_task_id`, P3-12) aren't shown on Today; the task is.
- **Today:** the day's events sit on the path among the tasks: untimed tasks first (as before), then timed tasks and events together in time order, then Still open. An event is a quiet row with a small square on the line, its title muted and its time below ("09:30–09:45", "Until 01:00", "From 22:00"), nothing to tap. All-day events (and timed ones covering the whole day) are one line at the top: "All day · Christmas Day". Events count towards the path's five rows. A timed task now says its time under its title ("18:00 · Health"). Times are on the 24-hour clock.
- **Free hours (D-098d, built here rather than in P3-13):** **Free time for goals** in Settings → Goals sets a window for weekdays and for weekends (D-098d's 18–22 and 10–18 offered, off until switched on). With it set, the week's hours for all goals are the window minus busy calendar time inside it (overlaps counted once; free, all-day and deleted events not counted), replacing the typed hours in the fit, Weekly adjust's hours free, and the goal conversation's prompt. Laptop (`stats/goals.py`) and phone (`goalStats.ts`) count it alike, checked by the shared cases. The setting doesn't depend on the calendar being connected: without events it's just the window.
- A real read of the owner's calendar on a throwaway copy of the database: 5 events in 1.8 s, then an incremental read with nothing new in 0.5 s. Nothing is written to Google.

**D-112 — Calendar write as built (P3-12)** · 2026-12-25 · accepted · D-097, D-098g, D-098h, D-098i, D-110, D-111, PHASE_3_PLAN P3-12
- **The owner's answers:**
  - *Where a time is set:* an optional Time in Capture → Task, and a small sheet on Today (tap an open task's text) with its day, time and length. A repeating task keeps its days there.
  - *Length:* an event's new length in Google comes back as the task's `est_minutes`. For a goal's weekly action that changes its planned and done hours; a one-off's hours still come from the plan.
  - *One occurrence* moved or deleted in Google stays Google's own; Spark keeps the usual time that day. P3-14 brings real exceptions (D-110).
  - *Repeat:* a series' new days, start or end in Google come back when a task can hold the rule (one daily, weekly, monthly or yearly rule). Any other rule is ignored and the task's stays; its next edit in Spark writes Spark's rule over it.
- **The privacy guard:** `calendar_write` is the only module that writes events. `outgoing` builds every one from a `Slot` (title, day, time, minutes, rule, zone), never from a task, and `_write` sends nothing else. Tests check the exact body, that no other module writes to a calendar, and every write of every test for private words. `ending`, which ends a series, sends only a repeat rule.
- **Who changed it** is read by comparing each side with `sent`, what they last agreed on, kept in `tasks.calendar`. Only one side changed: that side stands, whatever the clocks say (an edit made offline earlier but synced later is still sent; editing a task's notes doesn't undo a move in Google). Both changed: the last write wins (D-098i), as a whole. Taking a change from Google stamps the task later than it was, so devices accept it.
- **No duplicates:** the link is saved with each sync, and before any insert the event is looked up by `spark_task_id`. An event found without a link is taken as the task's. A second event carrying the same id (a copy, or a series split with "This and following events") is an ordinary event.
- **Removing** takes what's still to come: a future event is deleted; a series that has begun is ended now (`UNTIL`), so its past stays, and the same series comes back when the task is open again; a past event is left alone. A task whose day is already past is never added.
- **Made all-day in Google:** the task keeps the new day and loses its time, so the event leaves the Spark calendar (an untimed task isn't there).
- **The Spark calendar** is always read. Its tasks' events aren't kept in `calendar_events`: they show as the task, and a goal's own hours don't count as busy time against its free window. Deleted in Google, the calendar is made again and the tasks are sent to the new one; nothing is unscheduled by that.
- **Time zones:** an event carries the laptop's IANA zone (Google needs it to repeat across clock changes), named by `tzlocal`, which APScheduler already brings; nothing was added to the dependencies. In a new zone, 18:00 stays 18:00.
- **The switch** is `settings.calendar_send_tasks` (on until switched off), `PATCH /calendar`, then a sync at once; if Google can't be reached, the worker keeps trying. Disconnect leaves the events in Google.
- **Checked against the real Google** on a throwaway database with made-up tasks (`scripts/calendar_write_check.py`, 15 behaviours, with nothing left to sync after each change), and the "done when" walked in the browser: timed offline, in Google after one sync, moved there, moved on the device. Everything written was deleted.

**D-113 — Time slots as built (P3-13)** · 2026-12-26 · accepted · D-097, D-098a, D-098c, D-098d, D-107, D-109, D-112, PHASE_3_PLAN P3-13
- **The owner's answers:**
  - *No free window set:* the plan stays untimed, and the plan screen says "Set when goals can have time, and Spark can give these a time." with a link to Settings. Start works either way.
  - *Moving days:* yes, when a day is full. The plan's days are tried first; only a session that doesn't fit moves to a free day, at most one a day, and the screen shows the resulting days before Start.
  - *What blocks a weekly slot:* every event in the next two weeks; later one-time events don't.
  - *The gap:* 15 minutes by default, changed in Settings → Goals (0–120, a server setting cached on the device).
- **Placement** is `place_slots` (`services/goal_slots.py`) and its twin `placeSlots` (`lib/goalSlots.ts`), checked by `goalSlots.cases.json`. Slots start on a quarter of an hour, inside the window, with the gap around events, timed tasks and other slots (not at the window's edges). Weekly actions go first (most sessions, then longest), then one-offs, each on the least loaded of seven days.
- **One time for all of an action's days,** because a task has one `start_time`. It's the earliest that keeps the most of the plan's days. So with separate evening and weekend windows, an action on every day has no time that suits all seven and stays untimed, and a Saturday session can move into the week. Splitting an action into two tasks was set aside: its hours, pause and "3 of 5" all count one task.
- **Slots are worked out live until Start.** Only what the person set (`start_time`) or cleared (`no_time`) is stored on the target; Start places the rest again from what the device last had, then writes every slot. A time set by hand is kept even over an event, and the rest goes around it. **Let Spark choose** gives it back. A cleared one isn't counted in "{n} actions have no time yet."
- **An existing task the plan links** keeps a time it has; one with only a date gets a time on that date.
- **Weekly adjust:** what the plan keeps isn't moved. New and carried one-offs go anywhere in next week that's free. A carried one with nowhere to go is on Monday, untimed. A lighter week for an action with a time only uses days it already has (`fewer_days`), because the model's other days may be taken.
- **After Start the task is what counts:** the goal page shows the task's own time, so a move on Today or in Google shows there. A resumed goal keeps its old times, even if something has since been put on them.

Open design questions (memory confidence, companion note in Phase 1, recurring tasks in "Still open", and others) are tracked in `DESIGN_REVIEW.md` until answered; record the answers here as new entries.

**D-114 — The calendar grid: the last answers, and one-day changes** · 2026-12-27 · accepted · D-107, D-109, D-110, D-112, PHASE_3_PLAN P3-14
- **Palette (the owner's choice):** four colours, tokens in `design-system.md` §1: Ochre, Malachite, Fig, Lotus. Every pair stays apart in normal and in red-green colour-blind sight, and from the companion's blue and `--attention`. A fifth (a green) was offered and set aside: some pairs came too close in light mode. Nothing chosen shows in `--line-strong`. A name is always written on a block, so colour is never the only sign.
- **Six tabs:** Today, Calendar, Track, Brain, Journal, More. D-110 said "a fifth tab", but five existed already. At 360 px each is about 57 px wide.
- **Where a colour is chosen:** a goal's in the ⋯ menu on its page, a calendar's beside its name in Settings → Calendar.
- **"This one"** can move an occurrence, change its length, or skip it. The same changes made to one occurrence in Google come back to the task (this replaces D-112's "stays Google's own").
- **"3 of 5":** a moved occurrence counts in the week it lands in, so one week becomes "of 4" and the next "of 6". A skipped one still counts in its own week's number ("3 of 5" stays).
- **How it's kept:** `tasks.exceptions`, a map from the occurrence's *original* day to where it went or that it's skipped. `payload.occurrence_date` on `task_done` keeps naming the original day, so a moved occurrence can't be mistaken for another one on the same day. An entry whose day the rule no longer has does nothing.
- **Google wipes one-day changes when a series' time or rule changes** (seen on the real Google). So when Spark changes the series it writes the still-valid one-day changes again, and a series moved in Google drops Spark's too. A skipped day put back is sent as `status: "confirmed"`, the one field added to P3-12's guard; it says nothing about the person.
- **"Every week"** onto another weekday changes the rule and the goal's days with it, past weeks included. It's offered only when the rule can take the new day: not one the task already has, nor a rule without weekdays (every day, every month).
- **On the grid:** drags are for a mouse or pen; a finger scrolls and swipes, so the phone moves by the sheet. A waiting capture draft comes back when an empty place is tapped, whatever its type, so a stray tap never loses it.
- **Settings reach the phone:** the calendar screen refreshes the colours and the free window from the laptop when it's reachable. Before, only opening Settings did.

**D-115 — Model evals for the goal tasks: `gemma4:e4b` stays on all four (P3-15)** · 2026-12-27 · accepted · D-090, D-102, D-103, D-107, PHASE_3_PLAN P3-15
- **Sets:** `goal_clarify` 30 cases, `plan_goal` 28, `adjust_note` 26, `lighten_week` 26, all made up, drafted by Claude and approved by the owner before any model ran (`docs/evals/goal-sets.md`, written by `scripts/eval.py sets`). They use P2-24's harness and the handlers' own prompts and checks, now pure functions. `run_case` also copies what the worker does for a goal: the fixed question on the conversation's retry, and the lighter second plan.
- **The owner's rules:** a plan uses at least half the hours given and at most 10% over; a timed metric target plus an action for the same activity is counted twice; when something got done, a note that names anything not started fails.
- **Results** (both models on every case; keep, median seconds):

  | Task | `gemma4:e4b` | `qwen3.5:4b` |
  | --- | --- | --- |
  | goal_clarify | **20/30**, 12 s | 15/30, 26 s |
  | plan_goal | **11/28**, 25 s | 9/28, 42 s |
  | adjust_note | **21/26**, 17 s | 15/26, 24 s |
  | lighten_week | 18/26, 17 s | 17/26, 20 s |

- **Choice:** `gemma4:e4b` for all four, so no route and no `.env` change. `qwen3.5:4b` led on none. The lighter week is a tie in practice (one case), and so nearly is the plan (two); a tie stays on the default, which is faster and needs no model swap.
- **The checks were corrected after the run,** by reading all 220 answers, and the stored answers scored again. Before: 20–15, 10–9, 19–14, 20–18 (gemma first), so no choice depended on it. Unfair fails removed: "Practise song 1" and "song 2" taken for one thing; gathering photos for studying them; "meditation sessions" not counting as "Meditate"; "no runs were completed" read as a claim; "about 15" for 14.3. Lucky passes removed: a number that was true of something else in the week, and an unrelated open task named without its label.
- **What the chosen model still gets wrong** (tracker follow-up 18): it says a week with nothing done was "completed" (3 of 5 such weeks); it doesn't link an open task by its label in any plan; it misses a date said in the first answer; and its lighter week's own sum was over the free time in 14 of 25, so code scales the week while the summary stays as written. Fixing these means code or new prompt versions, not another of these two models, and is left for the owner to decide.
- **The table measures the model before D-116,** whose fixes change what Spark does with an answer, not the answers.

**D-116 — Three things the goal evals found, fixed in code** · 2026-12-27 · accepted · the owner asked for them · D-103, D-107, D-115
- **A week with nothing done gets a fixed note:** "Next week is open. One small step is enough to start with." The model had called such a week "completed" in 3 of 5 cases. It still proposes next week's one-offs.
- **An open task named without its label is linked** in a plan, as Weekly adjust already did, so it isn't made twice. The step takes the task's own name, so the match is strict: three quarters of the longer title's words, and the same numbers ("Book doctor appointment" isn't "Book dentist appointment"). A label the model gives comes first.
- **A lighter week's summary is written by code,** from the shape the person would get: "Easy run: Mon and Fri, 40 min each. Stretch: 10 instead of 20 min a day." The model wrote its summary before its sums were made to fit, so it could be untrue. This applies whether or not the week was scaled. The released prompt still asks for a summary, which is ignored.
- **Not fixed:** the conversation's missed dates and hours, and light plans; both need new prompt versions and a fresh eval run.
