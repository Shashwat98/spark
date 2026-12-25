# Technical Architecture

Spark runs entirely on my laptop (API, database, LLM) and syncs with an offline-first PWA on my Android phone over Tailscale. Every module writes into one shared Postgres core; all LLM work goes through a single job queue so nothing user-facing ever waits on the model.

Read with: `PRODUCT.md` (what and why), `DATA_MODEL.md` (tables), `DECISIONS.md` (why these choices).

---

## 1. Runtime topology

```mermaid
flowchart LR
  subgraph Phone["Android phone (PWA)"]
    UI1[React UI]
    IDB[(IndexedDB<br/>outbox + read cache)]
    UI1 <--> IDB
  end

  subgraph Laptop["Laptop"]
    API[FastAPI app<br/>REST + sync + static PWA]
    W[Worker<br/>job queue consumer]
    PG[(Postgres 16<br/>+ pgvector)]
    OL[Ollama<br/>LLM + embeddings]
    SX[SearXNG<br/>Phase 4]
    API <--> PG
    W <--> PG
    W --> OL
    W --> SX
  end

  Browser[Laptop browser] <--> API
  IDB <-- "Tailscale (HTTPS)\nsync when reachable" --> API
  W -- "arXiv / Semantic Scholar\n(research radar)" --> Internet((Internet))
  W -- "Google Calendar API\n(Phase 3, both ways)" --> Internet
```

| Process | Runs as | Notes |
| --- | --- | --- |
| Postgres + pgvector | Docker (`docker compose up -d db`) | Bound to 127.0.0.1 only |
| FastAPI app | `uvicorn` on the host | Serves the API and, in prod mode, the built PWA |
| Worker | separate Python process | Consumes `jobs`; one LLM job at a time. `just worker`, and started beside the API by `just serve` and `just dev` (D-064) |
| Ollama | native install on the host | Native for easier GPU access; OpenAI-compatible endpoint at `:11434/v1` |
| SearXNG | Docker, `--profile search` | Phase 4 only |
| Tailscale | host + phone | `tailscale serve` exposes the app over HTTPS on the tailnet only |

**As built (D-057):** `just serve` runs the API and the built PWA as one process on `127.0.0.1:8000`; `tailscale serve` publishes it as `https://spark.tail0f1784.ts.net` on the tailnet. Setup: `docs/SETUP_PHONE.md`.

**Why the PWA must be served over HTTPS:** service workers (offline mode) and persistent storage require a secure origin. `tailscale serve` provides a valid certificate for the laptop's tailnet name. On the laptop itself, `localhost` counts as secure.

---

## 2. Repository layout

```
spark/
├── CLAUDE.md                 # instructions for Claude Code
├── README.md
├── docker-compose.yml
├── .env.example
├── docs/                     # product, architecture, data model, roadmap, decisions, plans
├── prompts/                  # versioned LLM prompts (see §7)
├── backend/
│   ├── pyproject.toml        # managed with uv
│   ├── alembic/              # migrations
│   ├── app/
│   │   ├── main.py           # FastAPI app factory, routers, static PWA mount
│   │   ├── config.py         # pydantic-settings, reads .env
│   │   ├── db.py             # engine, session, syncable mixin
│   │   ├── auth.py           # single-user token / session
│   │   ├── models/           # SQLAlchemy models, one file per table group
│   │   ├── schemas/          # Pydantic API schemas
│   │   ├── api/              # routers: tracking, events, tasks, nodes, edges, journal, goals, review, sync, search
│   │   ├── services/         # domain logic (no FastAPI imports)
│   │   ├── sync/             # push/pull, LWW, conflict logging
│   │   ├── llm/              # client, router, prompt loader, structured output
│   │   ├── ingest/           # extract, chunk, embed
│   │   ├── radar/            # arXiv / Semantic Scholar clients, matching
│   │   ├── stats/            # SQL aggregates for reviews and patterns
│   │   ├── export/           # markdown + CSV exporter
│   │   └── worker/           # job loop, handlers per job kind
│   └── tests/
└── frontend/
    ├── package.json          # pnpm
    ├── vite.config.ts        # vite-plugin-pwa
    └── src/
        ├── app/              # routing, layout, providers
        ├── features/         # today, tracker, brain, journal, goals, review, settings
        ├── components/       # shared UI
        ├── lib/
        │   ├── api.ts        # typed client (generated from OpenAPI)
        │   ├── db.ts         # Dexie schema (mirror of syncable tables)
        │   ├── sync.ts       # outbox, push/pull loop, connectivity
        │   └── ids.ts        # UUIDv7
        └── styles/           # design tokens from Claude Design
```

---

## 3. Backend

- **FastAPI + SQLAlchemy 2 (async) + Pydantic v2**, managed with `uv`. Alembic for migrations.
- `services/` holds all domain logic so the same functions serve the API, the worker and tests.
- The API generates an OpenAPI schema; the frontend client types are generated from it (`openapi-typescript`) so the two never drift.
- **Auth:** single user. Phase 1: a long random bearer token from `.env`, exchanged for an HTTP-only session cookie on login. The app is only reachable on localhost and the tailnet, but auth stays on anyway. The cookie is stateless (issue time + HMAC keyed from the token), lasts 400 days, and survives restarts (D-039).

### API surface (by phase)

All endpoints below are served under the `/api` prefix (e.g. `POST /api/sync/push`), so they never collide with the PWA's own routes (D-038). Exceptions: `GET /health` and the share-target action `/share-target` stay at the root.

| Area | Endpoints | Phase |
| --- | --- | --- |
| Tracking | `GET/POST /areas`, `GET/PATCH/DELETE /areas/{id}`, the same for `/trackers`; `GET/POST /metrics`, `GET/PATCH /metrics/{id}` (no DELETE on metrics; archive instead), `POST /metrics/{id}/new-version`, `GET /metrics/{id}/versions`. DELETE is a tombstone | 1 |
| Events | `POST /events`, `GET /events?metric_id&kind&from&to&limit`, `GET /events/{id}` | 1 |
| Tasks | `GET/POST /tasks`, `GET/PATCH/DELETE /tasks/{id}`, `POST /tasks/{id}/complete`, `GET /tasks/today?date=` | 1 |
| Sync | `POST /sync/push`, `GET /sync/pull?cursor=` | 1 |
| Stats | `GET /stats/metric/{id}`, `GET /stats/area/{id}`, `GET /stats/today` | 1 |
| Settings | `GET/PATCH /settings` (display name; D-051. Hours a week for all goals from Phase 3; D-101) | 1 |
| Export | `POST /export` (also nightly) | 1 |
| Nodes (captures) | `GET/POST /nodes`, `GET/PATCH/DELETE /nodes/{id}` for notes, ideas and links, stored unprocessed (D-043) | 1 |
| Nodes / edges | All node types; `GET/POST /edges` (`?node_id&src&dst&type&status`; `dst=` lists backlinks), `GET/PATCH/DELETE /edges/{id}`, `POST /edges/{id}/keep`, `/dismiss`; `GET /graph/local/{node_id}?hops=1\|2&types=&area_id=&since=` (D-072) | 2 |
| Ingest | `GET /links/preview?url=` (title, source, year for the capture sheet; D-073), `POST /ingest/file`, `POST /ingest/journal-import?filename=&modified=&dry_run=` (one raw text or Markdown file a request; P2-18, D-084), `POST /share-target` | 2 |
| Search | `POST /search` + `GET /search/{job}`, `POST /chat/notes` + `GET /chat/notes/{job}`: interactive jobs the app polls (D-076) | 2 |
| Journal | `POST /journal/think` (the next Think with me question: an interactive `think_question` job; `GET /journal/think/{job_id}` polls it; P2-19, D-085). Distill has no endpoint: it's a synced `distill_requested` event (D-023, D-086) | 2 |
| Radar | `GET /radar/matches`, `POST /radar/run` | 2 |
| Jobs | `GET /jobs?status=`, `GET /llm/status` (is Ollama reachable, queue depth) | 2 |
| Tracker setup | `POST /trackers/propose` (Spark's sketch from a sentence: an interactive `sketch_trackers` job; `GET /trackers/propose/{job_id}` polls it; nothing is written until the device keeps it; P2-22, D-088) | 2 |
| Companion | `POST /companion/note {day}` (today's note: at once when it still stands, else a `companion_note` job), `GET /companion/note/{job_id}` (P2-23, D-089) | 2 |
| Goals | `POST /goals/clarify` (a `goal_clarify` turn the app polls), `POST /goals/{id}/plan` and `/trim` (`plan_goal` jobs that write a suggested plan), `GET /goals/{id}/fit`, `POST /goals/{id}/adjust-note` and `/lighten`. Start, pause, finish and adjusts are synced node and task edits made on the device, so they work offline (D-098a) | 3 |
| Calendar | `GET /calendar` (the state for Settings), `GET /calendar/connect?return_to=` (a page in the laptop's browser: on to Google's consent page, the `calendar` scope with PKCE; refused unless `return_to` is on 127.0.0.1), `GET /calendar/callback` (public: Google comes back here with a single-use `state`, then on to Settings with `?calendar=…`), `POST /calendar/disconnect` (revokes), `GET/PATCH /calendar/calendars` (the list fresh from Google; which to read; P3-10, D-108), `PATCH /calendar` (send timed tasks to Google or not, P3-12), `POST /calendar/sync` (Settings' Sync calendar now, both ways; the worker also syncs every 10 minutes: reads, then sends the timed tasks through `calendar_write`, the only module that writes events, P3-11, P3-12, D-111, D-112); events reach devices as read-only synced `calendar_events` (D-097) | 3 |
| Review | `GET /review/week`, `POST /review/week`, `GET /review/month`, `/companion-facts` CRUD | 4 |

---

## 4. Offline sync protocol

Goal: the phone works fully for capture while the laptop is off, and reconnecting never loses or duplicates data.

**Client side (Dexie):**
- Mirror tables for every syncable table, plus `outbox(id, table, row_id, op, row_json, queued_at)` and `meta(key, value)` holding `pull_cursor`.
- Every local write = write the row + append to the outbox, in one Dexie transaction. A newer edit of a row replaces its queued entry in place, keeping its position so causal order holds (D-052); changes the server rejects move to a `rejected` table with the reason (D-050).
- On startup the app calls `navigator.storage.persist()` so Android doesn't evict the outbox under storage pressure.

**Push** — `POST /sync/push` with up to 500 outbox entries:
- Server upserts each row by `id`. If the row exists and the incoming `updated_at` is older than the stored one, the stored row wins; the discarded version goes to `sync_conflicts`.
- Tombstones (`deleted_at` set) are ordinary updates.
- Idempotent: re-sending the same batch is harmless (same ids, same timestamps).
- Response returns accepted ids; the client clears those from the outbox. Changes that can't be applied come back as `rejected` with a reason (the client keeps them aside for the "needs a look" state, D-036).
- Request: `{"changes": [{"table": "areas", "row": {…full row…}}]}`. Each change is applied in its own savepoint, so one bad change doesn't sink the batch. Changes are applied parents first (areas → trackers → metrics → nodes → edges → attachments → tasks → events), keeping their order within a table.
- Rows are checked with the same rules as the REST API, except a parent only has to exist, not be live: data made offline under something since deleted is kept. Tombstones get only structural checks, so a delete or Undo always applies. Server-owned fields sent by a client are ignored: `server_seq`, node `metadata` (except `save_pdf`, an edited `research_form` and `research_form_requested`, D-075, D-078, D-080), an edge's `reason`, `score` and `expires_at`, an attachment's `storage_path` (D-068), and a task's `calendar` (D-099). Tables only the laptop writes (`calendar_events`) are refused outright, tombstones included (D-099).

**Pull** — `GET /sync/pull?cursor=N`:
- Returns rows from all syncable tables (including the pulled-only `calendar_events`) with `server_seq > N`, ordered by `server_seq`, paged (1000 rows), plus the new cursor and `has_more`. Tombstones are included.
- No row can appear below a cursor already handed out: the `server_seq` trigger serialises writers with an advisory lock (migration `0002`), so numbers become visible in order.
- Client applies them with the same LWW rule (it may hold a newer unsynced local edit).

**Loop:** push, then pull, then (server side) enqueue LLM jobs for rows that just arrived (`map_quick_log`, `embed`, `link_suggest`…). Triggered on app open, on `online` events, every 60 s while reachable, and from a manual "Sync now".

**Read cache on the phone:** tracker structure, today's and this week's tasks, the last 30 days of events, recently opened nodes (bodies of up to ~200 most recent). Full-text and vector search are laptop-only.

**Conflict policy:** row-level last-write-wins on client `updated_at`. With one user, conflicts are rare; all are logged. If they become a problem, move to per-field LWW (see `DECISIONS.md`).

**Clock skew:** if a client timestamp (`created_at`, `updated_at`, `deleted_at`) is more than 24 h ahead of the server's clock on arrival, the server clamps it to the arrival time and logs a warning.

---

## 5. Job queue and worker

- Our own Postgres-backed queue (`jobs` table, `SELECT … FOR UPDATE SKIP LOCKED`; D-063), with `run_after` for backoff, a `dedupe_key` so re-sent work isn't queued twice, and a `lease_until` that returns a crashed worker's job to `queued`. No Redis, no `procrastinate`.
- **One LLM job at a time** (modest GPU). Embedding jobs may batch.
- **Priority:** interactive work (chat replies, tracker proposal, goal plan) = 10; post-sync mapping = 50; background extraction, radar = 100.
- **Ollama reachability:** the worker checks `GET /api/tags` before claiming LLM jobs. If unreachable, it waits with backoff; jobs stay `queued`. `GET /llm/status` exposes this so the UI can grey out LLM features.
- **Retries:** schema-validation failure → 1 retry with the validation error appended → `parked` with the error. Network/timeouts → up to 3 retries with backoff.
- Interactive endpoints enqueue a job and stream or poll its result; they never call Ollama inline from the request handler.

**As built (P2-03, D-069):**
- **Code:** queue operations in `app/services/jobs.py`; the loop in `app/worker/runner.py`; handlers registered per kind in `app/worker/handlers.py`; `python -m app.worker`.
- **Claims:** a claim takes the most urgent ready job (priority, then age; `run_after <= now()`), sets a 2-minute lease (extended every 40 s while the handler runs) and increments `attempts`.
- **Claim token:** `(id, attempts)`. Finishing, retrying or extending only applies while that claim is current, so a dead worker's late result is dropped.
- **Single LLM concurrency:** LLM jobs hold the Postgres advisory lock `spark.llm`, so even two workers never run two at once. Other jobs carry on meanwhile.
- **Ollama check:** only when LLM work is waiting. While Ollama is down, checks back off (5 s → 5 min) and LLM jobs stay queued with their attempts untouched.
- **Handler outcomes:**
  - `InvalidOutput` (or a pydantic `ValidationError`): one retry with the error in `previous_error`, then `parked`.
  - `Transient`, httpx transport errors and timeouts: retries after 30 s, 2 min and 10 min, then `parked`.
  - `Park`: `parked` at once, with the reason.
  - Anything else is a bug: `failed`, no retry.
- **Recovery:** every 30 s, running jobs with an expired lease go back to `queued`; after 4 tries they're `parked`. Ctrl+C hands the running job back without counting the attempt.
- **Kinds without a handler** stay queued until their ticket adds one.
- **After a sync push** (same transaction): new or edited captures (note, idea, link) queue `ingest_node` (priority 100); new quick logs queue `map_quick_log` (50); `distill_requested` events queue `distill_journal` (50). Each is deduplicated by row.

---

## 6. Ingestion and chunking

1. **Extract** — web: `trafilatura`; PDF: `pymupdf` (keeps page numbers); markdown/text: as is; journal import: parse dates from filename (`YYYY-MM-DD*`) or a leading heading, fall back to file mtime.
2. **Chunk** — structure-aware splitter:
   - Split by headings → paragraphs → sentences; never cut mid-sentence.
   - Pack to a target of ~600 tokens (min 400, max 800), overlap ~12%.
   - Record `locator` (page or heading path) and `seq`.
   - Inputs under one chunk stay whole.
   - Token counts from the embedding model's tokenizer if available, else a ~4 chars/token estimate.
3. **Summarise** — map-reduce: summary per chunk (≤ 3 sentences), then a summary of summaries stored as a `summary` chunk and in `nodes.metadata.summary`.
4. **Embed** — every `content`, `summary` and `research_form` chunk.
5. **Link** — see §8.

**As built (P2-07, D-073):** the `ingest_node` job (`app/worker/tasks/ingest_node.py`) reads each capture.
- **Thoughts:** their body is their text.
- **Links:** `app/ingest/links.py` reads them. arXiv papers come from the arXiv API, at least 3 s apart, with the abstract as text. YouTube comes from oEmbed (title and channel, no text). Other pages go through trafilatura to Markdown, with title, site, author and date. Plain text and Markdown are taken as they are.
- **PDF links** wait for P2-09 (now read; see below).
- **Safety:** every fetch, redirect hops included, refuses non-public addresses; there's a 5 MB cap and a descriptive User-Agent (`app/ingest/fetch.py`).
- **Failures:** gone or refused pages are parked with the site's answer; network trouble and 429/5xx are retried.
- **Saving:** the result is saved only if the capture hasn't changed meanwhile. Text queues `chunk_node`.
- **The backlog:** the worker sweeps captures that never had an ingest job, at start and then hourly. That's how Phase 1's captures are read.

**As built (P2-08, D-074):**
- **`chunk_node`** (no LLM, `app/ingest/chunker.py`): the chunker is pure and tested.
  - Headings make sections with their path, blank lines make paragraphs, and long paragraphs split into sentences (abbreviations, initials and decimals kept together).
  - Pieces pack to ~600 tokens (400–800), never mid-sentence. The only exceptions: a single sentence over 800 tokens is cut between words, and a long code block between lines.
  - A new section starts a chunk once the current one has 400 tokens; small sections merge.
  - Overlap is ~12% (72–120 tokens) of whole sentences from the chunk before, within one section.
  - Anything up to 800 tokens is one chunk. Pages (P2-09) give `{"page": n}` or `{"pages": [a, b]}`.
- **`summarise_node`** (LLM, prompts `chunk_summary` and `summary_reduce`):
  - Map: each chunk's summary of at most 3 sentences is saved on the chunk as it's written. A bad answer gets one immediate retry with the error, before the job-level retry.
  - Reduce: summaries, in groups of ~1,500 tokens, are summarised again until one is left.
- **`embed_node`** (Ollama): batches of 16, input `search_document: {title}\n\n{text}` for nomic, `embedding_model` recorded. It keeps going until no chunk is missing an embedding.
- **The worker's hourly sweep** also queues embedding for chunks no job is embedding.

PDF caveat: scanned PDFs have no text layer. Detect (no extractable text) and park with "needs OCR" rather than silently storing nothing. OCR is out of scope until needed.

**As built (P2-09, D-075):**
- **Files:** a PDF captured on a device is a `source` node with no address plus an `attachments` row. The device keeps the file in IndexedDB; after its row syncs, the sync engine uploads it (`PUT /api/attachments/{id}/file`, streamed and checked against the row's sha256 and size) into `DATA_DIR/attachments/<sha256>.pdf`. Arrival queues `ingest_node` with its own dedupe key, so an ingest already running can't swallow it.
- **Links:** a PDF link, or an arXiv paper with `save_pdf`, is downloaded (50 MB at most, arXiv requests 3 s apart) and kept as a laptop-made attachment unless `save_pdf` is off. A paper whose PDF can't be had keeps its abstract.
- **Reading:** `app/ingest/pdf.py` (pymupdf 1.x) reads text blocks in order, runs each block's lines into a paragraph and joins hyphenated words; pages are kept apart in a `pdf` extract. Fewer than 20 characters a page on average means scanned pages: `needs_ocr`, parked. Locked or broken files are `unreadable`; over 50 MB is `too_big`.
- **Big PDFs** (over 30 pages) are summarised at priority 200. Long summaries work in slices: after 2 minutes of the map step the job yields (`Yield`: back to the queue, same row, the attempt not counted), so new captures and embeddings go first. While a PDF is summarised, `metadata.reading` holds the page, and `/api/llm/status` reports it as `current_job.progress` ("Reading page 120 of 400").
- **The sweep** also queues links left `waiting_pdf` before P2-09, and files that arrived but weren't read.

**As built (P2-10, D-076): search and chat with notes.**
- **Both are interactive jobs** (priority 10), because embedding the query is an Ollama call and no request handler calls a model. `POST /api/search` or `POST /api/chat/notes` queues one (asking the same again while it waits returns the same job); the app polls `GET …/{job}`.
- **Hybrid retrieval** (`app/services/search.py`, plain SQL): the question's words (`plainto_tsquery`, joined with OR so a plainly worded question still finds the passage that answers it) against the GIN full-text index, ranked by `ts_rank_cd`, and cosine distance against the HNSW index over chunks embedded with the current model, 40 candidates each. Reciprocal rank fusion (k = 60) merges them; at most two chunks per note; only live, active nodes (not archived, not unkept radar papers). The query is embedded locally with the model's query prefix; with no embedder it's full text alone.
- **Chat** (`chat_notes`, prompt `chat_notes` v1): up to five passages, each cut to the ~1,400 characters around the sentences that share the most words with the question, numbered [1]…[n] with their page or section. The answer streams from Ollama and is saved on the job about twice a second, so the app shows it growing. The finished answer must cite passages that exist, or say "Your notes don't say."; otherwise it's cleared and retried once with the error. Nothing found: that answer without a model call.
- **A waiting question goes first:** a running summary yields before its next chunk when an interactive job is queued, so a question waits for one chunk at most.

---

## 7. LLM layer

```
llm/
  client.py      # one OpenAI-compatible client; base_url + model per task from config
  router.py      # task -> (provider, model, allow_external) ; private content forces local
  prompts.py     # loads prompts/<name>/v<N>.md with front-matter (model hints, schema name)
  structured.py  # call -> JSON-schema constrained output -> Pydantic validation -> retry once
```

- **Default:** everything to Ollama. Switching one task to an API = change its route in config. `private=true` content can never route externally (enforced in `router.py`, with a test).
- **Prompts are files** in `prompts/<task>/v<N>.md`. Every job records `prompt_name`, `prompt_version`, `model`. Never edit a released version in place; add `v<N+1>`.
- **Structured output:** Ollama's `format` parameter with the Pydantic model's JSON schema.
- **Context discipline:** small local models degrade with long prompts. Retrieval and map-reduce keep prompts short; confirmed `companion_facts` are injected (short) into conversational prompts.
- **Model selection** is empirical: pick 2–3 instruction models that fit the GPU, run each task's eval set (≈30 real inputs), and keep the one with the best keep-rate at tolerable latency. Record results in `docs/evals/`.

**As built (P2-04, D-070):**
- **Router** (`router.py`): `route(task, private=…)` has no default for `private`, so every caller decides. Tasks run on the local Ollama with `LLM_MODEL` (or `EMBED_MODEL`) unless `LLM_ROUTES` names another model or `provider: external`. A private request on an external route is sent to the local model instead. The routes come from the evals (D-090): `gemma4:e4b` by default, `radar_judge` on `qwen3.5:4b`. Rerun them with `backend/scripts/eval.py` (sets in `backend/tests/evals/`, results in `docs/evals/models.md`) before changing a model or a prompt. `check_route` refuses any private request whose host isn't loopback, and the client calls it again just before sending.
- **Client** (`client.py`): `openai` 3.x, `max_retries=0` (the queue retries), 900 s timeout. `chat_json` asks for JSON constrained by a schema (`response_format: json_schema`, strict); `embed` returns vectors in input order. Local models get `reasoning_effort="none"`: without it `qwen3.5` spends its whole budget thinking and answers nothing, and Ollama ignores `think: false` on this endpoint. Errors become the worker's outcomes: connection, rate limit and server errors are `Transient`; a model that isn't pulled is `Park`; an empty answer is `InvalidOutput`.
- **Prompts** (`prompts.py`): front matter plus `## system` / `## user`, with `$name` variables. A retry appends the last error (`RETRY_NOTE`). `prompts/released.json` pins each released file's SHA-256, and a test fails if one changes or a new file isn't released (`scripts/release_prompts.py`).
- **Structured output** (`structured.py`): `generate(ctx, prompt, variables, Model, private=…)` routes, records the prompt and model on the job, calls `chat_json` with the model's JSON schema and validates the answer with the same model. An invalid answer raises `InvalidOutput`, and the worker's single retry (D-069) passes the error back through `ctx.previous_error`. There's no second retry inside `structured.py`.
- **Handlers** live in `app/worker/tasks/`, one module per task; importing the package registers them. The first is `llm_check` (what a short text is about); `scripts/llm_smoke.py` runs it end to end against the real Ollama.
- **No request handler can reach a model:** a test fails if anything under `app/api/`, or `main.py` or `serve.py`, imports `app.llm`, `app.worker` or `openai`.

---

## 8. Linking and the research radar

The highest-value link is **my idea ↔ active research**. Everyday links matter less.

**Research form.** For every `idea` node (and notes I mark as ideas), job `research_form` asks the LLM for: core claim or question, 5–15 technical terms, likely arXiv categories / subfields, and 2–3 search queries. Stored as a `research_form` chunk (embedded) plus `radar_queries` rows.

**Link suggestions (any new node).**
1. Embed the new node's chunks (and research form if it's an idea).
2. Nearest neighbours by cosine similarity over `content` and `research_form` chunks, top 10 nodes, excluding existing edges.
3. LLM judge (batched) returns for each candidate: related yes/no, edge type, one-line reason. Keep "yes" above threshold as `edges.status='suggested'`, `expires_at = now + 30d`.
4. Weight idea↔source pairs higher than other pairs; it's fine to drop low-scoring everyday pairs entirely.

**As built (P2-12, D-078): research forms.**
- **Where it lives:** `nodes.metadata.research_form` (core question, 5–15 terms, 1–5 subfields in words, 2–3 queries, `written_by`), so it syncs to the phone and shows offline. The `research_form` chunk and the idea's active `radar_queries` are derived from it on the laptop (`app/services/research_forms.py`) and always mirror it: a query that leaves the form is deactivated, a new one added. The chunk is embedded, then linking runs again for the new pairs it brings.
- **When Spark writes one:** `chunk_node` queues `research_form` (priority 100) for an idea with text and no form, or whose text changed since Spark's form was written (`source_sha`); the hourly sweep does the same for ideas that never had a job. Prompt `research_form` v1; the answer is validated (terms and queries counted, queries 2–12 words, no repeats) and dropped if the idea changed while the model wrote.
- **The person's edits:** a device writes the form with `written_by: "you"` (`lib/researchForm.ts`, used by the note page in P2-14). Sync takes only that (Spark's form echoed back changes nothing), and the same push rebuilds the chunk and queries. Spark never replaces a form the person edited; Regenerate (SCREENS §6.5) comes with P2-14.
- **An idea that becomes a note** loses its chunk and active queries; the form stays in its metadata in case it's an idea again.
- **Private ideas** are written locally (the router guard) and their queries are active: the radar (P2-13) may send queries, never the idea (the owner's choice).

**As built (P2-11, D-077): link suggestions.**
- **When:** `embed_node` queues `link_suggest` (priority 100, one per node) once it has embedded something, so a long document is judged again after its summary is embedded. The worker's hourly sweep queues it for embedded nodes that never had one (nodes from before P2-11).
- **Candidates** (`app/services/suggestions.py`, plain SQL): up to 16 of the node's embedded chunks (a long PDF is sampled evenly), each with its 30 nearest chunks by cosine. Each other node keeps its best similarity. Only live, active notes, ideas, sources, topics, people and goals count: journal entries wait for Distill (P2-20), and unkept radar papers are the radar's. Pairs that have ever had an edge, either way round and of any status (a live `dismissed` edge is the "never again" memory), or that were judged before, are skipped. The best 10 at similarity ≥ 0.55 go to the judge; none means no model call.
- **The judge** (`link_judge` v1): one call for all candidates, each with its summary or best chunk (~500 characters) against the node's own summary or first chunk. For each: a one-line reason, related or not, `relates_to` / `extends` / `contradicts`, and strong / some / weak. Every candidate must be judged once, or the job retries with the error.
- **Saving:** every verdict goes into `link_suggestions`. Related pairs score similarity × strength (1 / 0.75 / 0.4), ×1.25 for idea↔source. The best ones at score ≥ 0.4 become `suggested` edges (from the node to its neighbour), at most 3 per node, with `expires_at` 30 days on. A pair that gained an edge while the model was thinking is skipped.
- **Fading** needs no schedule: past `expires_at`, an untouched suggestion is hidden wherever suggestions are read, and counted as faded.
- **Quality signal:** `GET /api/links/stats` reads `link_suggestions` joined with each edge's current status, by pair type, prompt version and model. Settings → "Suggestion quality" shows it. The eval (`backend/scripts/link_eval.py`, `backend/tests/evals/corpus/link_judge.json`) scores the judge on a throwaway database.

**Radar (scheduled, e.g. nightly when the laptop is on).**
1. For each active `radar_queries` row: query the arXiv API and Semantic Scholar for papers since `last_run_at`.
2. De-duplicate by arXiv id / DOI. Store new papers as `source` nodes with `status='suggested'` (abstract in metadata). They stay out of the main graph until kept.
3. Embed abstracts; match against `research_form` chunks; LLM judge as above.
4. Surface in the Brain's "Research matches" feed and in the weekly review: "New paper relates to your idea X because …".
5. Rate limits: respect arXiv's guidance (one request every ~3 s) and Semantic Scholar's limits; set a descriptive User-Agent with a contact email from `.env`.

**As built (P2-13, D-079): the radar.**
- **When:** the worker checks every 5 minutes and queues `radar_fetch` once a night, at the first chance after 03:00 (the export's rule, D-056), when some idea has queries; "Check for papers now" in Settings (`POST /api/radar/run`) queues one too. `settings["radar"]` remembers when it was asked for, so a failed night isn't retried every 5 minutes.
- **`radar_fetch`** (no LLM, `app/radar/sources.py`): for each active query of a live idea, the arXiv API (the query's words OR'd, limited to papers submitted since the query last ran, 30 days back the first time, by relevance) and the Semantic Scholar Graph API (the query as is, published since that date), up to 5 papers each. arXiv requests are 3 s apart; Semantic Scholar's 1 s with `SEMANTIC_SCHOLAR_API_KEY`, 3 s without, and a 429 leaves it out for the rest of that run. Every request carries the User-Agent with `RADAR_CONTACT_EMAIL`. If arXiv fails for every query, the run is retried with the job backoff.
- **Papers** (`app/services/radar.py`): suggested `source` nodes with `metadata.radar`, one per paper (uuid5 of arXiv id / DOI / Semantic Scholar id), their abstract as their one content chunk, embedded. A paper you already saved isn't suggested.
- **`radar_match`** (one per idea, after the embeddings): the radar papers found for the idea, by cosine similarity to its research-form chunk (≥ 0.6), the best 5, go to `radar_judge` v1 in one call with the idea and its form. Each verdict is a `link_suggestions` row; the best related one at score ≥ 0.5 becomes a suggested edge paper → idea with the reason, at most 1 per idea per night (the owner's choice: a quiet feed). It fades after 30 days like any suggestion.
- **API:** `GET /api/radar/status` (Settings' line), `GET /api/radar/matches?status=new|kept|dismissed&idea_id=` (SCREENS §5.1's Match). The feed (P2-16) reads the synced nodes and edges on the device.

**Quality signal.** Keep vs dismiss per suggestion type, prompt version and model, shown on a small internal stats page. This is how prompts and thresholds get tuned.

---

## 9. Frontend

- React + TypeScript + Vite; `vite-plugin-pwa` (Workbox) for the service worker and manifest; TanStack Query for server data when online; Dexie for the offline store; Tailwind with design tokens exported from Claude Design.
- **Data flow:** UI reads from Dexie (always available) and writes to Dexie + outbox. The sync engine reconciles with the server. Laptop-only features (search, graph, chat, LLM actions) read from the API directly and show an "available when your laptop is on" state when unreachable.
- **Share target:** the manifest declares `share_target` (POST to `/share-target`), so "Share → Spark" from any Android app creates a capture. Offline, the service worker stores it in the outbox.
- **Graph:** Sigma.js + graphology (WebGL), local graph by default, Louvain clustering from graphology-communities-louvain. Custom node and edge programs draw the SCREENS §4 shapes and dashed links; the radial layout is our own; a DOM button layer gives keyboard and screen-reader access (D-065).
- **Editor:** a plain Markdown textarea (SCREENS §6.4) with `[[wikilink]]` autocomplete against cached node titles; rendered with `react-markdown` (D-062). No editor library.
- **The note page (P2-14, D-080):** `/note/$noteId` (`features/note/`), read entirely from Dexie: the body rendered with `react-markdown` 10.1.0 (raw HTML off; `[[links]]` turned into `wikilink:` links first, outside code, by `withWikilinkHrefs`), the research form, suggested links and Linked. Every change goes through the repository and `afterNodeSaved`, so mentions stay in step offline. Its logic is in `lib/notes.ts`; the node shapes in `components/NodeShape.tsx`.
- **Connectivity indicator:** always visible, quiet: "Synced", "3 waiting to sync", "Laptop offline — capture still works".

---

## 10. Stats and reviews

- All numbers are SQL (in `stats/`), never computed by the LLM.
- Pattern candidates (Phase 4): rolling averages, week-over-week deltas, and pairwise relationships between daily metrics (Spearman correlation) only when there are ≥30 paired days; report direction and strength in words ("tends to", "noticeably"), not coefficients, with the data a tap away.
- The LLM receives a compact JSON of computed findings + confirmed companion facts and writes the narrative. It never sees raw journal text unless the user includes it.

---

## 11. Export and backup

- Nightly (and on demand): markdown per node (YAML front matter: id, type, dates, links as `[[title]]`), CSV per metric and for tasks, JSON for the tracker structure.
- Written to `EXPORT_DIR` (outside the code repo). Optionally a separate **private** git repo for history.
- `pg_dump` nightly to the same location. Restoring from `pg_dump` is the primary recovery path; the export is for portability.
- As built (P1-18, D-056): `app/export/` (`service.py` reads one snapshot and writes the files, `render.py` formats them, `dump.py` runs `pg_dump` inside the `spark-db` container, `schedule.py` is the APScheduler job). `POST /api/export` runs it; `GET /api/export` returns the folder and the last result. Folder layout and restore steps: `docs/BACKUP.md`.

---

## 12. Testing and quality

- Backend: `pytest` with a real Postgres (docker) for integration tests. Must-have tests: sync idempotency and LWW, metric versioning rules, private-routing guard, chunker boundaries (no mid-sentence cuts, overlap, locators).
- Frontend: `vitest` for the sync engine (outbox, cursor, conflict application) and offline behaviour.
- LLM: eval sets per task in `backend/tests/evals/` (inputs + expected properties), run manually, results in `docs/evals/`.
- CI (GitHub Actions): lint + type check + unit tests. No LLM calls in CI.
