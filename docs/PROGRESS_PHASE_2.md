# Progress — Phase 2

The status board for **Phase 2** (second brain, journal and research radar). **Read this first in a new session**, after `CLAUDE.md`. `docs/PROGRESS.md` holds Phase 0 and Phase 1, the working notes that apply to every phase (shell quirks, running the app, test hygiene), and the decisions up to D-059.

- Ticket detail and acceptance criteria live in `docs/PHASE_2_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 2 ticket, in the same branch as the ticket.

**Last updated:** 2026-10-26. P2-11 merged (#39, D-077); P2-12 (research forms, D-078) is in review (PR #40). Next is **P2-13**, the research radar: start with its briefing below, which lists the questions to ask the owner first. The Phase 1 gate (14 days of logging) runs alongside.

---

## Now

| | |
| --- | --- |
| Current phase | **2**, built while the **Phase 1 gate** runs (D-060) |
| Last ticket merged | **P2-11** Suggested links (PR #39) |
| In review | **P2-12** Research form for ideas (PR #40) |
| Next | **P2-13** Research radar (briefing below) |
| Phase 1 gate | Day 4 of 14 (logging began 2026-10-23). A bug found while logging comes before the next Phase 2 ticket |
| Blocked tickets | None. The Phase 2 design defaults are confirmed (D-066) |
| Dev database | Migrated to **`0007_link_suggestions`** (head) |

**Waiting on you:**
1. **After merging P2-12, restart `just serve`** with Ollama running. The worker's sweeps then write your idea's research form and judge link suggestions for your captures (one idea and one source today). Nothing shows them yet (the note page is P2-14, the graph P2-15); Settings → "Suggestion quality" counts suggestions.
2. **Look over the eval sets:** `docs/evals/chat_notes.json` (P2-10), `docs/evals/link_judge.json` (P2-11; topic groups and expected pairs) and `docs/evals/research_form.json` (P2-12; casual ideas and the terms a form should use). All were drafted by Claude for you to approve or change.
3. **Log daily** for the Phase 1 gate, some of it offline on the phone; run `just serve` whenever the phone should sync.
4. **When convenient** (not blocking):
   - the screenshots in `artifacts/screens/p2-05/` (AI status), `artifacts/screens/p2-07/` (link preview), `artifacts/screens/p2-09/` (PDF capture, "Also save the PDF", page progress), `artifacts/screens/p2-10/` ("Ask your notes") and `artifacts/screens/p2-11/` ("Suggestion quality"), and the copy they flag in `docs/DESIGN_REVIEW.md` (D-071, D-073, D-075, D-076, D-077);
   - quitting Ollama with `just serve` running, to see "Synced · AI paused" on the phone (P2-25 repeats this).
5. **Phase 1 leftovers:** reinstall Spark on the phone for the new icon; rename the tracker "Check-in-Laptop-Rename" back to "Check-in"; the backdating proposal (D-053) and the other open items in `docs/DESIGN_REVIEW.md`.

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
| P2-09 | PDFs and attachments | B | ✅ | #35 | D-075; uploads to `DATA_DIR` by sha256; PDF capture offline (Dexie v3 `files`); pymupdf 1.x with page locators (migration 0006); "Also save the PDF"; big PDFs at 200 with page progress; long summaries yield between slices |
| P2-10 | Hybrid search and chat with notes | L | ✅ | #37 | D-076; search and chat are interactive jobs the app polls; RRF over any-word full text and vectors; streamed answers in the job row, citations validated; "Ask your notes" on Brain; eval 14/15 |
| P2-11 | Suggested links | L | ✅ | #39 | D-077; `link_suggest` after embedding; `link_suggestions` (migration 0007) judges a pair once; stats from edges' current status; fading is read-time; Settings → "Suggestion quality"; eval 17/17 in group, 9/9 expected |
| P2-12 | Research form for ideas | L | 🔄 | #40 | D-078; form in `metadata.research_form` (synced, editable offline → yours); chunk and radar queries derived; `chunk_node` queues it, sweep for old ideas; eval 8/8 valid, 32/32 terms |
| P2-13 | Research radar | L | ⏳ | | Next. Briefing below |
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
  - `0006_pdf_extracts`: `extracts.format` gains `pdf`;
  - `0007_link_suggestions`: every pair the link judge looked at (server-only).

  Models live in `app/models/jobs.py`, `app/models/ingest.py` and `app/models/graph.py` (`LinkSuggestion`).
- **Sync:** edges and attachments sync (D-068), with rules in `app/services/edges.py` and `app/services/sync.py`. The device store is Dexie version 3 (`edges`, `attachments`, and `files` for uploads, D-075).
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

  Released prompts: `llm_check`, `chunk_summary`, `summary_reduce`, `chat_notes`, `link_judge` and `research_form` (all v1).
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
- **Search and chat with notes** (P2-10, D-076):
  - `app/services/search.py` (hybrid retrieval, `fuse`), `app/services/asking.py` (start or reuse an interactive job), `POST`/`GET /api/search` and `/api/chat/notes`;
  - handlers `search` and `chat_notes` (`focus`, citation validation, partial answers via `queue.report`); `client.chat_stream`;
  - summaries yield to a waiting interactive job (`queue.interactive_waiting`);
  - `lib/askNotes.ts` and `features/brain/AskNotes.tsx` (the composed panel).
- **Suggested links** (P2-11, D-077):
  - `app/services/suggestions.py`: candidates (nearest nodes by chunk, never a pair with any edge or verdict), `save_verdicts` (score, cap 3, `extends` from the neighbour that builds on the node), `stats`;
  - the `link_suggest` handler (prompt `link_judge` v1), queued by `embed_node` and by the sweep (`queue.sweep_unlinked`);
  - `GET /api/links/stats`; `lib/suggestionStats.ts` and `features/settings/SuggestionStatsPage.tsx` (`/settings/suggestions`, linked from Settings' status panel);
  - `isLiveSuggestion` in `lib/links.ts`: what P2-14 and P2-15 use to hide faded suggestions.
- **Research forms** (P2-12, D-078):
  - `app/services/research_forms.py`: `needs_form`, `apply` (the chunk and active `radar_queries` mirror the form), `accept_edit` (sync takes only `written_by: "you"`), `sweep`;
  - `app/schemas/research_forms.py` (`DeviceForm` in sync's `DeviceMetadata`); the `research_form` handler (prompt `research_form` v1), queued by `chunk_node` and the sweep;
  - `lib/researchForm.ts` (`researchFormOf`, `editResearchForm`) for P2-14 and P2-15.
- **Scripts:**
  - `backend/scripts/research_form_eval.py`: the research-form eval (`_e2e` only; asks arXiv about each query);
  - `backend/scripts/chat_eval.py`: the chat-with-notes eval (throwaway `_e2e` database only);
  - `backend/scripts/link_eval.py`: the suggested-links eval (`_e2e` only; `--rejudge`, `--rescore`);
  - `backend/scripts/llm_bench.py`: the model benchmark;
  - `scripts/llm_smoke.py`: one real `llm_check` through the queue;
  - `scripts/release_prompts.py`: pins new prompt files.
- **Tests:** 556 backend, 395 frontend (after P2-12).

---

## Follow-ups and known risks (Phase 2)

1. **Reference lists in summaries (P2-08).** A page's "References" or "External links" sections are chunked, summarised and embedded like the rest, and can colour the document summary ("also includes a bibliography"). PDFs too: "Attention Is All You Need" ends in four bibliography chunks (D-075). Consider dropping such sections before chunking (D-074).
2. **Summaries are slow:** ~41 s per chunk on this laptop, so a 400-page PDF takes ~4½ hours (D-074). A big PDF's summary runs at priority 200 in 2-minute slices (D-075) and yields to a waiting question before its next chunk (D-076), so a question waits for one chunk at most (~40 s) on top of its own ~50 s.
3. **Link preview quirks (D-073):** Wikipedia's site shows as its publisher ("Wikimedia Foundation, Inc."), and its year is the article's first date. Both are flagged in DESIGN_REVIEW.
4. **Composed copy awaiting review:** the AI queue lines and job names (D-071), and the link preview card (D-073), in DESIGN_REVIEW.
5. **The real-phone AI check** (quit Ollama → "Synced · AI paused") hasn't been done on the phone yet; P2-25 repeats it.
6. ~~Keep/dismiss stats~~: done (D-077), read from the edges' current status rather than counted in `set_status`.
7. **The radar schedule** is a `TODO(phase-2)` in the worker loop, for P2-13. Fading needed no schedule (D-077).
8. **Partial answers** stream into the job row and the app polls (D-076); Think with me (P2-19) can reuse `queue.report` and `client.chat_stream`.
9. **PDF leftovers (D-075):** the phone's page count is only a best guess (compressed PDFs show the size only); a tombstoned attachment keeps its file; nothing opens a saved PDF yet (SCREENS §5.3's "opens the local copy" comes with P2-16); the real-phone share is checked in P2-25.
10. **Chat with notes (D-076):** the model hedges on "most" or "first" questions (eval question 2); bibliography chunks can be retrieved; only the last question is kept, for this visit; journal entries aren't chunked until P2-17/P2-18. Search has no screen yet (P2-15's graph search).
11. **Suggested links (D-077):** reasons sometimes say "This item" (a `link_judge` v2 can fix it); Wikipedia titles keep " - Wikipedia"; a node re-embedded while its `link_suggest` runs isn't judged again until its next edit; suggestions show nowhere yet (P2-14, P2-15 use `isLiveSuggestion`).
12. **Research forms (D-078):** the model sometimes adds terms the idea doesn't say; Regenerate and the form's display come with P2-14; the eval's any-word arXiv search is noisy, so P2-13 should search more precisely.

---

## P2-13 briefing (Research radar)

Spec: `PHASE_2_PLAN.md` P2-13, ARCHITECTURE §8 ("Radar"), SCREENS §5.1 (the data a match needs: title, authors, year, source, url, pdfUrl, idea, reason, foundAt, status), DATA_MODEL "Edges" (research matches need no table: a `source` node with `status = 'suggested'` and `metadata.radar`, plus a suggested edge from the paper to the idea, D-068).

**Acceptance criteria:**
- Nightly (and `POST /radar/run`): the arXiv API and Semantic Scholar for papers since `last_run_at`; de-duplicate by arXiv id / DOI; papers become `source` nodes with `status = 'suggested'`.
- Embed abstracts, match against research forms, LLM judge with a one-line reason; `GET /radar/matches`.
- Respect rate limits (arXiv ~1 request / 3 s), descriptive User-Agent with `RADAR_CONTACT_EMAIL`; optional `SEMANTIC_SCHOLAR_API_KEY`.
- **Done when:** one nightly run produces matches with reasons for the owner's ideas, within the rate limits.

**What's already there** (paths checked 2026-10-26):
- **Queries:** `radar_queries` rows, the active ones mirroring each idea's research form (D-078); `last_run_at` is unset. Private ideas' queries are active too (the owner's choice).
- **arXiv:** `app/ingest/links.py` has `_arxiv_fetch` (3 s apart, process-wide lock) and Atom parsing (`ATOM`, `arxiv_paper`); `app/ingest/fetch.py` sets the User-Agent with `RADAR_CONTACT_EMAIL` (in `app/config.py`). There's no Semantic Scholar client and no `SEMANTIC_SCHOLAR_API_KEY` setting yet.
- **Papers as nodes:** `source` nodes with `status = 'suggested'` are already hidden from search, linking candidates and the graph unless they're the centre's own suggestion (`services/search.py`, `services/suggestions.py`, `services/graph.py`). Only the laptop may make a node `suggested` (`services/nodes.py`).
- **Judging:** P2-11's machinery (`services/suggestions.py`, `link_judge` v1) judges a node against its neighbours; a radar match judges a paper against one idea's research form. Reuse it or write a `radar_judge` prompt.
- **The worker:** `run_forever` has a `TODO(phase-2)` for the nightly radar next to the hourly sweep (`app/worker/runner.py`). The AI queue already labels `radar_fetch` ("Checking new papers") and `radar_match` ("Matching papers to ideas").
- **The eval's lesson (D-078):** OR'ing a query's words on arXiv drags in noise ("Sun" brought number-theory papers). Search more precisely: AND the words, quote two-word terms, or rank by embedding before judging.

**Decide or ask at the start:**
- **When "nightly" is:** a fixed hour (like the export's first chance after 03:00, D-056) or the first run after the laptop wakes? And how far back the first run looks (e.g. 30 days).
- **How much per run:** papers per query, matches per idea per night, and a minimum similarity before the judge, since each judge call takes ~40–60 s on this laptop.
- **Semantic Scholar:** without a key its shared rate limit often answers 429. Use it only with a key, or try and back off? Getting a key is the owner's call.
- **The judge:** reuse `link_judge` (paper as candidate, idea as subject) or a separate `radar_judge` prompt that sees the research form?
- **Where `POST /radar/run` lives** for the owner (Settings? nothing until P2-16's feed?) and what `GET /radar/matches` returns (SCREENS §5.1's Match).
- **Dedup and keep:** Keep is fixed (node `active`, edge `kept`, D-068). Should a dismissed paper's node be archived, and should the same paper matching a second idea get a second edge?

**First steps in the new session:** pull `main`, read this file, `docs/PROGRESS.md`'s working notes, `PHASE_2_PLAN.md` P2-13, ARCHITECTURE §8, SCREENS §5, D-068, D-073 (safe fetching, arXiv spacing), D-077 and D-078; check Docker (`just db`) and Ollama are running; state P2-13's acceptance criteria and ask the questions above; then branch `p2-13-research-radar`. Real arXiv and Semantic Scholar requests are fine against a throwaway database with a scratch `DATA_DIR`.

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
- **Evals that download PDFs** (chat and link evals: the arXiv paper's PDF) must run with `DATA_DIR` set to a scratch folder as well as `DATABASE_URL` on `spark_e2e`; otherwise the PDF lands in the real `DATA_DIR` (P2-11 did that once and removed it).
- **The research-form eval:** `backend/scripts/research_form_eval.py` seeds `docs/evals/research_form.json`, writes the forms (~5 minutes) and asks arXiv about every query (3 s apart, retried once), writing `docs/evals/research_form-results.md`. `--rewrite` forgets the forms first; `--rescore` only asks arXiv again.
- **The link eval:** `backend/scripts/link_eval.py` seeds the chat corpus plus `docs/evals/link_judge.json`, processes it and runs the real judge (~20 minutes), writing `docs/evals/link_judge-results.md`. `--rejudge` forgets the verdicts first; `--rescore` rewrites the report from stored verdicts (the summary applies the thresholds as built, so threshold changes need no model calls).
- **The chat eval:** `backend/scripts/chat_eval.py` (with `DATABASE_URL` on `spark_e2e`) seeds `docs/evals/chat_notes.json`, processes it (no summaries) and asks every question, writing `docs/evals/chat_notes-results.md`. `--ask-only` skips seeding; `--rescore` scores the stored answers without asking again. A full run is ~15 minutes on this laptop. Run Python with `-u` so its progress shows in the log.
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
| D-076 | Search and chat with notes as interactive jobs the app polls; RRF over any-word full text and vectors; focused passages; validated citations; "Ask your notes" on Brain |
| D-077 | Suggested links: `link_suggest` after embedding; a pair judged once (`link_suggestions`, migration 0007); stats from edges' current status; fading at read time; `extends` from the neighbour; min score 0.5; "Suggestion quality" in Settings |
| D-078 | Research forms: in `metadata.research_form`, synced; edits make it yours; chunk and radar queries derived; old queries deactivated; private ideas' queries may go out; free-text subfields |
