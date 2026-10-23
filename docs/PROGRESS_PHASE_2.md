# Progress — Phase 2

The status board for **Phase 2** (second brain, journal and research radar). **Read this first in a new session**, after `CLAUDE.md`. `docs/PROGRESS.md` holds Phase 0 and Phase 1, the working notes that apply to every phase (shell quirks, running the app, test hygiene), and the decisions up to D-059.

- Ticket detail and acceptance criteria live in `docs/PHASE_2_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 2 ticket, in the same branch as the ticket.

**Last updated:** 2026-10-23. P2-09 in review (#35, D-075). Next is **P2-10**, hybrid search and chat with notes. The Phase 1 gate (14 days of logging) runs alongside.

---

## Now

| | |
| --- | --- |
| Current phase | **2**, built while the **Phase 1 gate** runs (D-060) |
| Last ticket merged | **P2-08** Chunker, summaries, embeddings (PR #33); the tracker split (PR #34) |
| In review | **P2-09** PDFs and attachments (PR #35) |
| Next | **P2-10** Hybrid search and chat with notes (briefing below) |
| Phase 1 gate | Day 1 of 14 (logging began 2026-10-23). A bug found while logging comes before the next Phase 2 ticket |
| Blocked tickets | None. The Phase 2 design defaults are confirmed (D-066) |
| Dev database | Migrated to **`0006_pdf_extracts`** (head) |

**Waiting on you:**
1. **Rotate `SPARK_API_TOKEN`** (P2-09 session): its value showed in the session output while signing a test browser in. Generate a new one (`python -c "import secrets; print(secrets.token_urlsafe(48))"`), put it in `.env`, restart `just serve`, and sign the phone in again.
2. **Add `DATA_DIR`** to `.env` (a folder outside the repo, e.g. `C:/Users/singh/spark-data`), then restart `just serve`. Until it's set, PDFs wait on the phone. Then try sharing a PDF to Spark from the phone, offline and online.
3. **Restart `just serve`.** It runs the API, the PWA and the worker. On start the worker reads your 2 unprocessed captures (an idea and a YouTube link), then chunks, summarises and embeds them.
4. **Log daily** for the Phase 1 gate, some of it offline on the phone; run `just serve` whenever the phone should sync.
5. **When convenient** (not blocking):
   - the screenshots in `artifacts/screens/p2-05/` (AI status), `artifacts/screens/p2-07/` (link preview) and `artifacts/screens/p2-09/` (PDF capture, "Also save the PDF", page progress), and the copy they flag in `docs/DESIGN_REVIEW.md` (D-071, D-073, D-075);
   - quitting Ollama with `just serve` running, to see "Synced · AI paused" on the phone (P2-25 repeats this).
6. **Phase 1 leftovers:** reinstall Spark on the phone for the new icon; rename the tracker "Check-in-Laptop-Rename" back to "Check-in"; the backdating proposal (D-053) and the other open items in `docs/DESIGN_REVIEW.md`.

---

## How we work (Phase 2)

Same rhythm as Phase 1 (`docs/PROGRESS.md`, "How we work"):
- One branch per ticket (`p2-NN-short-name`) from an up-to-date `main`.
- At the end: `just lint` and `just test`, screenshots for UI, tick the plan, a `D-0NN` entry, update this file.
- Push, open the PR, **add its number to this file before CI runs**, and wait for both CI jobs.
- The owner merges and replies "Merged. Go ahead".
- Ask before installing anything, pulling a model, or adding a dependency outside CLAUDE.md's list.
- Real-model and real-network checks run against a **throwaway database** (`spark_e2e`), never the owner's dev data.

---

## Setup for Phase 2

- **Laptop:** CPU only (Intel i5-1340P, 16 GB, Iris Xe, no NVIDIA GPU). Slow is fine (D-002).
- **Ollama 0.40.8** (D-067): `qwen3.5:4b` (default instruction model), `gemma4:e4b`, `llama3.1:8b`, `nomic-embed-text` (default embedder, 768 dimensions) and `qwen3-embedding:0.6b`. Benchmarks are in `docs/evals/baseline.md`.
- **`.env`:**
  - `OLLAMA_BASE_URL=http://127.0.0.1:11434/v1` (never `localhost`; see the notes below);
  - `DATA_DIR`: where uploaded PDFs live (outside the repo; D-075);
  - `LLM_MODEL=qwen3.5:4b`, `EMBED_MODEL=nomic-embed-text`, `EMBED_DIM=768`;
  - optional: `LLM_ROUTES`, `LLM_EXTERNAL_BASE_URL`, `LLM_EXTERNAL_API_KEY`, `RADAR_CONTACT_EMAIL`.
- **Settled before P2-01:**
  - D-060: Phase 2 runs alongside the Phase 1 gate.
  - D-061: model candidates.
  - D-062: dependencies, each added by its ticket. Added so far: openai, httpx (runtime), pgvector, pyyaml, trafilatura, pymupdf (1.x, D-075); types-pyyaml (dev). Still to come: react-markdown, sigma, graphology, graphology-communities-louvain. python-multipart isn't needed (D-075).
  - D-063: our own Postgres job queue.
  - D-064: the worker is its own process.
  - D-065: the graph renders with Sigma.js.
  - D-066: design defaults confirmed.

---

## Tickets

Plan: `docs/PHASE_2_PLAN.md`. Status key: ✅ merged · 🔄 in review or in progress · ⏳ not started.

| # | Ticket | Track | Status | PR | Notes |
| --- | --- | --- | --- | --- | --- |
| — | Phase 2 plan and decisions | — | ✅ | #25 | D-060 to D-066 |
| P2-01 | Model baseline and embedding choice | L | ✅ | #26 | D-067; Ollama 0.40.8; `qwen3.5:4b` + `nomic-embed-text` (768); `docs/evals/baseline.md` |
| P2-02 | Phase 2 schema: jobs, chunks, radar queries, attachments | B | ✅ | #27 | D-068; migration `0003` (pgvector); edges and attachments sync; Dexie v2 resets the pull cursor once |
| P2-03 | Job queue and worker | L | ✅ | #28 | D-069; claim token (id, attempts), leases, advisory LLM lock, retries; `just serve` and `just dev` start the worker |
| P2-04 | LLM layer: client, router, prompts, structured output | L | ✅ | #29 | D-070; private guard tested; thinking off locally; `llm_check` ran on the real Ollama |
| P2-05 | AI status in the app | F | ✅ | #30 | D-071; worker heartbeat; only runnable work counts; pill "Synced · AI paused"; `?state=ai-paused`; 37 screenshots |
| P2-06 | Nodes and edges API, edge sync, wikilinks | B | ✅ | #31 | D-072; mentions derived on laptop and device with UUIDv5 ids; local graph with caps; `lib/links.ts` keep/dismiss offline |
| P2-07 | Ingestion: links and text | L | ✅ | #32 | D-073; `extracts` (migration 0004); safe fetching; backlog sweep; `processed` fix; live link preview in the capture sheet |
| P2-08 | Chunker, summaries, embeddings | L | ✅ | #33 | D-074; pure chunker with 20 invariant tests; resumable map-reduce (migration 0005); embeddings with nomic prefixes; a 67k-character article in 22 min |
| P2-09 | PDFs and attachments | B | 🔄 | #35 | D-075; uploads to `DATA_DIR` by sha256; PDF capture offline (Dexie v3 `files`); pymupdf 1.x with page locators (migration 0006); "Also save the PDF"; big PDFs at 200 with page progress; long summaries yield between slices |
| P2-10 | Hybrid search and chat with notes | L | ⏳ | | Next. Briefing below |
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

**Phase 2 gate:** 50+ notes in the brain (including imported journal entries), at least one research match the owner found useful, and more suggested links kept than dismissed. The Phase 1 gate must pass first (D-060).

---

## What exists in Phase 2

- **Migrations:**
  - `0003_phase2_schema`: `jobs`, `chunks` (`vector(768)`, HNSW and full-text indexes), `radar_queries`, `attachments` (syncable), and the `vector` extension;
  - `0004_extracts`: text read from links;
  - `0005_chunk_summaries`: `chunks.summary`;
  - `0006_pdf_extracts`: `extracts.format` gains `pdf`.

  Models live in `app/models/jobs.py` and `app/models/ingest.py`.
- **Sync:** edges and attachments sync (D-068), with rules in `app/services/edges.py` and `app/services/sync.py`. The device store is Dexie version 2 (`edges`, `attachments`).
- **Job queue and worker** (P2-03, D-069):
  - `app/services/jobs.py` handles enqueue with dedupe, claims, the claim token, recovery, and the sweeps for unread captures and unembedded chunks;
  - `app/worker/runner.py` is the loop (one LLM job at a time via an advisory lock, the Ollama check with backoff, retries, leases, the heartbeat);
  - handlers live one per module in `app/worker/tasks/`: `llm_check`, `ingest_node`, `chunk_node`, `summarise_node`, `embed_node`;
  - `just worker`, also started by `just serve` and `just dev`.
- **LLM layer** (`app/llm/`, P2-04, D-070):
  - `router.py`: the private guard (private content never leaves the laptop);
  - `client.py`: openai 3.x; thinking off locally with `reasoning_effort="none"`;
  - `prompts.py`: `prompts/<task>/v<N>.md`, pinned by `prompts/released.json`;
  - `structured.py`: `generate`, plus `generate_retrying` for many-step jobs;
  - `embeddings.py`: document and query prefixes.

  Released prompts: `llm_check`, `chunk_summary` and `summary_reduce` (all v1).
- **AI status** (P2-05, D-071):
  - `GET /api/llm/status` and `GET /api/jobs`;
  - the worker heartbeat in `settings["worker"]` (`app/services/ai_status.py`);
  - `lib/aiStatus.ts` feeds the pill ("Finding connections…", "Synced · AI paused") and Settings' AI queue row;
  - "AI is off on the laptop" on AI actions, "Needs the laptop" for everything else (`laptopUnavailableReason`).
- **Nodes, edges, graph, wikilinks** (P2-06, D-072):
  - nodes of every type;
  - `/api/edges` (CRUD, keep, dismiss) and `GET /api/graph/local/{id}?hops=1|2` (`app/services/graph.py`);
  - wikilinks in `app/services/wikilinks.py` ↔ `frontend/src/lib/wikilinks.ts`, tested on the shared `lib/wikilinks.cases.json`;
  - offline link actions in `lib/links.ts`; `repo.putDerived` for derived rows.
- **Ingestion** (P2-07, D-073):
  - `app/ingest/fetch.py`: public addresses only, a size cap, a User-Agent;
  - `app/ingest/links.py`: arXiv API, YouTube oEmbed, trafilatura;
  - the `ingest_node` handler and the backlog sweep;
  - `GET /api/links/preview` and the capture sheet's live preview (`lib/linkPreview.ts`).
- **Chunks, summaries, embeddings** (P2-08, D-074):
  - `app/ingest/chunker.py` (pure) and `app/ingest/text.py` (a link's page plus "Your note", or a body);
  - `chunk_node` → `embed_node` (priority 50) and `summarise_node` (priority 100, resumable per chunk) → `embed_node` for the summary.
- **PDFs and attachments** (P2-09, D-075):
  - `app/services/attachments.py` (storage under `DATA_DIR`, uploads, laptop downloads) and `PUT`/`GET /api/attachments/{id}/file`;
  - `app/ingest/pdf.py` (pymupdf, pages, scanned detection); `ingest_node` reads files, PDF links and arXiv PDFs;
  - `metadata.save_pdf` from devices; `metadata.pdf.pages`; `metadata.reading` and `current_job.progress` while summarising;
  - the `Yield` job outcome (`app/worker/handlers.py`); `summarise_node` works in 2-minute slices;
  - on the device: `lib/files.ts` (hashing, page count, uploads), Dexie v3 `files`, the PDF type and "Also save the PDF" in the capture sheet, the share target keeping the file;
  - the export mirrors `DATA_DIR/attachments`.
- **Scripts:**
  - `backend/scripts/llm_bench.py`: the model benchmark;
  - `scripts/llm_smoke.py`: one real `llm_check` through the queue;
  - `scripts/release_prompts.py`: pins new prompt files.
- **Tests:** 511 backend, 379 frontend (after P2-09).

---

## Follow-ups and known risks (Phase 2)

1. **Reference lists in summaries (P2-08).** A page's "References" or "External links" sections are chunked, summarised and embedded like the rest, and can colour the document summary ("also includes a bibliography"). PDFs too: "Attention Is All You Need" ends in four bibliography chunks (D-075). Consider dropping such sections before chunking (D-074).
2. **Summaries are slow:** ~41 s per chunk on this laptop, so a 400-page PDF takes ~4½ hours (D-074). Since P2-09 a big PDF's summary runs at priority 200 in 2-minute slices (D-075), but an LLM job claimed mid-slice still waits up to ~2 minutes for the lock: chat with notes (P2-10) will feel that.
3. **Link preview quirks (D-073):** Wikipedia's site shows as its publisher ("Wikimedia Foundation, Inc."), and its year is the article's first date. Both are flagged in DESIGN_REVIEW.
4. **Composed copy awaiting review:** the AI queue lines and job names (D-071), and the link preview card (D-073), in DESIGN_REVIEW.
5. **The real-phone AI check** (quit Ollama → "Synced · AI paused") hasn't been done on the phone yet; P2-25 repeats it.
6. **Keep/dismiss stats** aren't counted yet: there's a `TODO(phase-2)` in `services/edges.set_status` for P2-11.
7. **The radar and fade schedules** are `TODO(phase-2)` in the worker loop, for P2-13 and P2-11.
8. **Streaming partial answers** for interactive jobs (chat with notes, Think with me) isn't built yet; it comes with P2-10 and P2-19.
9. **PDF leftovers (D-075):** the phone's page count is only a best guess (compressed PDFs show the size only); a tombstoned attachment keeps its file; nothing opens a saved PDF yet (SCREENS §5.3's "opens the local copy" comes with P2-16); the real-phone share is checked in P2-25.

---

## P2-10 briefing (Hybrid search and chat with notes)

Spec: `PHASE_2_PLAN.md` P2-10, ARCHITECTURE §6–7 (retrieval, the LLM layer), D-067 (prompt processing ~40 tokens a second, so answers stream), D-070 (private content stays local), D-074 (query prefix `search_query:` in `app/llm/embeddings.py`).

**Acceptance criteria:**
- `GET /search?q=&mode=hybrid`: full-text plus vector search over chunks, with a merged ranking.
- `POST /chat/notes`: an interactive job (priority 10) that answers from retrieved chunks and **cites the chunks used**; streamed or polled.
- Laptop-only, with an "available when your laptop is on" state.
- **Done when:** an answer cites the right chunks for a hand-made set of questions.

**What's already there:**
- `chunks` has a GIN full-text index (`to_tsvector('english', text)`) and an HNSW cosine index on `embedding` (768, nomic). Chunk locators give pages for PDFs (`{"page": n}` / `{"pages": [a, b]}`) and heading paths, so citations can say "p. 4".
- `embeddings.py` has the document and query prefixes; `client.chat_json` turns thinking off locally.
- `aiUnavailableReason` gives "Needs the laptop" / "AI is off on the laptop" for AI actions (D-071).
- Interactive jobs wait for the LLM lock: a summary slice can hold it for up to ~2 minutes (D-075).

**Decide or ask at the start:**
- **Streaming or polling** for the answer (follow-up 8): stream the tokens from the worker (how do they reach the app?) or poll the job? Ask.
- **Where chat with notes lives in the UI.** Check SCREENS for it; if it isn't specified, ask before building a screen.
- **The merged ranking:** reciprocal rank fusion is the usual default; say so, or ask if weights are wanted.
- **The hand-made question set:** the owner writes it, or Claude drafts it from the real notes for the owner to approve (on a throwaway copy, never by reading private journal content into the repo).
- **Should an interactive job pre-empt a running summary slice** sooner than its 2 minutes?

## Working notes for Phase 2

General notes (tool paths, shell quirks, running the app, signing a test browser in, test hygiene, screenshots) are in `docs/PROGRESS.md`. These are specific to Phase 2.

- **Ollama:**
  - Talk to it on `127.0.0.1`, never `localhost`: on Windows `localhost` tries IPv6 first and adds ~2 s per request (D-067).
  - The model runner shows up as `llama-server` in Task Manager, not `ollama`.
  - Local chat calls need `reasoning_effort="none"`, or `qwen3.5` spends its whole budget thinking (D-070). `client.chat_json` already does this.
- **The benchmark:** rerun it with the command in `docs/evals/baseline.md`, with stderr sent to `artifacts/bench/bench.log` so the owner can watch (`Get-Content artifacts\bench\bench.log -Wait`). Prompts must differ per run, or Ollama's prompt cache fakes the prompt speed.
- **Writing an LLM task:**
  1. Add `prompts/<task>/v1.md` and run `uv run python scripts/release_prompts.py` (from `backend/`).
  2. Add a handler module in `app/worker/tasks/` and import it in `tasks/__init__.py`.
  3. Call `generate(ctx, prompts.load(task), variables, OutputModel, private=…)`, or `generate_retrying` for one step of many.

  Never edit a released prompt; add `v2`. Check against the real model with a script like `scripts/llm_smoke.py`.
- **Job handlers:** `@handler(kind, uses_llm=…)`. Raise `InvalidOutput` (one retry with `ctx.previous_error`), `Transient` (backoff) or `Park` (needs a person); anything else fails the job. Read with one session, do slow work outside any transaction, then save with a fresh session and check nothing changed meanwhile (see `ingest_node`).
- **Testing AI states without touching Ollama:** run the API and worker with `OLLAMA_BASE_URL=http://127.0.0.1:11999/v1` (a dead port) and queue an `llm_check` job; restart without it to watch the job run. Delete test jobs afterwards. Use `?state=ai-paused` for screenshots.
- **Testing against real links or models:**
  - Create a throwaway database (`spark_e2e`) and `alembic upgrade head` with `DATABASE_URL` pointing at it.
  - Run an API on :8001 and a worker with the same `DATABASE_URL`, plus a second Vite on :5175 with `SPARK_API=http://127.0.0.1:8001`.
  - Drop the database afterwards, and stop every process you started (a `pnpm`/`uv` child can outlive its task; find it with `Get-NetTCPConnection`).
  - In tests, `fetch.use_transport` mocks the web and `client.use_transport` (an httpx2 `MockTransport`) mocks Ollama.
- **Wikilinks:** any parsing change goes into both `app/services/wikilinks.py` and `frontend/src/lib/wikilinks.ts`, with a case in `frontend/src/lib/wikilinks.cases.json`. Never change `MENTIONS_NAMESPACE`.
- **Migrate the dev database in the ticket** that adds a migration, so the merged worker never meets a missing table (P2-07 nearly did).
- **Dev states** now include `?state=ai-paused` (D-071). `?state=ai-working` shows a big PDF being read ("Reading page 120 of 400", D-075).
- **Testing PDFs:** make them with pymupdf (`page.insert_textbox`); `tests/test_pdf.py` has `make_pdf`, `book` and `scanned`. For the share target, use the built PWA (`app.serve` on :8001 against `spark_e2e`), let the service worker take control, go offline, `fetch("/share-target", {method: "POST", body: formData})`, then open "/". Playwright can't pass a buffer over 50 MB to `setInputFiles`; build the file in the page with `DataTransfer` instead.
- **Signing a test browser in:** never let the generated login code reach the output. `playwright-cli run-code` echoes the code it ran, so filter its output to the result line only (P2-09 leaked the token that way).
- **Python edit scripts in heredocs** turn `"\n"` into real newlines. Use the Edit tool for any line that holds `\n`.

---

## Decisions in Phase 2

Details in `docs/DECISIONS.md`.

| ID | Decision |
| --- | --- |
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
| D-075 | PDFs and attachments: uploads by sha256 to `DATA_DIR`, PDF capture offline, pymupdf 1.x pages, `save_pdf`, big PDFs at 200 with progress, `Yield` slices |
