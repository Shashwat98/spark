# Phase 2 Plan — Second brain, journal and research radar

Goal: capture becomes understanding. Ideas and links captured on the phone are read, chunked, embedded and linked on the laptop; ideas are matched to new research papers; the journal becomes a place to think, with the companion asking questions and distilling what's worth keeping. Everything still captures offline; the LLM only ever works in the background (ROADMAP Phase 2).

Work through tickets **in dependency order**, one per Claude Code session where possible. Each ticket lists what "done" means. Tick the box when its acceptance criteria pass, tests are green and (for UI tickets) screenshots have been checked.

**UI sources of truth:** `SCREENS.md` and `design-system.md` > `DESIGN.md` > mockups > guessing (never; ask). Open questions marked **Phase 2** in `docs/DESIGN_REVIEW.md` must be answered before the ticket that needs them.

**Status (2026-10-23): agreed.** Written at the end of Phase 1 and reviewed with the owner; the decisions below are settled as D-060 to D-066. Phase 2 is built while the **Phase 1 gate** runs (14 of 14 days logged, some offline on the phone, nothing lost or duplicated; logging began 2026-10-23; D-060).

---

## Before starting

### The laptop (measured 2026-10-23)
- **CPU only:** Intel Core i5-1340P (12 cores, 16 threads), **16 GB RAM**, Intel Iris Xe integrated graphics. Ollama runs models on the CPU; there is no NVIDIA GPU.
- Ollama 0.20.5 is installed with `llama3.1:8b` (4.9 GB) pulled. No embedding model yet.
- Consequences: favour 3–8B instruction models at Q4 and a small embedding model; expect a few tokens a second. Background jobs are fine (slow is acceptable, D-002). Interactive features (chat with notes, Think with me) must stream and say they're thinking; never block. Keep RAM headroom for Postgres, the API and a browser: one model loaded at a time.

### Already done in Phase 1
ROADMAP lists the **Android share target** under Phase 2; it was built in P1-16 (D-054) and checked on the phone in P1-19. Thought and link captures have been stored unprocessed since Phase 1 (D-022), so P2-07 starts with a backlog.

### Decisions settled with the owner (2026-10-23)
1. **Gate (D-060):** all of Phase 2 is built now, in this plan's order, while the 14-day logging carries on. A bug found while logging comes before the next Phase 2 ticket; the Phase 2 gate can't pass before the Phase 1 gate has.
2. **Models (D-061):** instruction candidates `qwen3:4b` and `gemma3:4b` (or a newer same-size model from either family), with `llama3.1:8b` as the 8B reference; embedding candidates `nomic-embed-text` (768) and `qwen3-embedding:0.6b` (up to 1024). About 6.7 GB; P2-01 confirms exact tags and sizes and asks before each pull.
3. **Dependencies (D-062):** backend `openai`, `httpx` (runtime), `pgvector`, `trafilatura`, `pymupdf`, `pyyaml`, `python-multipart`; frontend `react-markdown`, `sigma`, `graphology`, `graphology-communities-louvain`. Each is added by the ticket that first needs it. Not added: an editor library (plain textarea), a tokenizer, nltk, an XML library, `d3-force`, `remark-gfm`.
4. **Job queue (D-063):** our own on Postgres, with `run_after`, `dedupe_key` and `lease_until` added to `jobs`.
5. **Worker (D-064):** its own process (`python -m app.worker`, `just worker`), started beside the API by `just serve` and `just dev`. It owns the radar and fade schedules.
6. **Graph rendering (D-065):** Sigma.js with custom node and edge programs, our own radial layout, and a DOM layer for keyboard and screen readers.
7. **Design defaults (D-066):** all confirmed as written: Journal always dark; Think with me hidden offline, Distill queued; the sketch's inline progress; 50 MB PDFs at the lowest priority with progress; graph caps 12 / 16; no push notifications; an unresolved `[[link]]` creates a note on tap.
8. **From Phase 1, still open** (not blocking Phase 2): backdating (D-053), the audit questions (D-057), the loader questions (D-058), and where the in-app logo goes. They're in `docs/DESIGN_REVIEW.md` §C.

---

## Build order

Tracks: **L** (LLM, worker and processing), **B** (backend APIs and sync), **F** (frontend foundation), **S** (screens). L and B can run in parallel with F; screens need their APIs.

| # | Ticket | Track | Needs |
| --- | --- | --- | --- |
| P2-01 | Model baseline and embedding choice | L | — |
| P2-02 | Phase 2 schema: jobs, chunks, radar queries, attachments | B | 01 |
| P2-03 | Job queue and worker | L | 02 |
| P2-04 | LLM layer: client, router, prompts, structured output | L | 03 |
| P2-05 | AI status in the app (`/llm/status`, pill, Settings) | F | 04 |
| P2-06 | Nodes and edges API, edge sync, wikilinks | B | 02 |
| P2-07 | Ingestion: links and text, processing Phase 1 captures | L | 04, 06 |
| P2-08 | Chunker, map-reduce summaries, embeddings | L | 07 |
| P2-09 | PDFs and attachments (upload, PDF capture, page numbers) | B | 08 |
| P2-10 | Hybrid search and "chat with my notes" | L | 08 |
| P2-11 | Suggested links: judge, keep/dismiss, fade, stats | L | 08, 06 |
| P2-12 | Research form for ideas | L | 08 |
| P2-13 | Research radar (arXiv, Semantic Scholar) | L | 12, 11 |
| P2-14 | Note / idea page and editor | S | 06, 11 |
| P2-15 | Brain graph (local view, filters, clusters) | S | 14 |
| P2-16 | Research matches feed | S | 13, 14 |
| P2-17 | Journal: list, editor, always dark | S | 06 |
| P2-18 | Journal import | L | 17, 08 |
| P2-19 | Think with me | S | 17, 04 |
| P2-20 | Distill to brain | S | 17, 11 |
| P2-21 | Quick-log mapping and capture suggestions | S | 04, 10 |
| P2-22 | Tracker sketch from a sentence | S | 04 |
| P2-23 | Today's companion note from the LLM | S | 04 |
| P2-24 | Model evals per task (`docs/evals/`) | L | 10, 11, 12, 19, 20, 21 |
| P2-25 | Phone pass, screenshot pass, audit | — | all |

---

### P2-01 · Model baseline and embedding choice
- [x] Check the exact tags and sizes of the D-061 candidates on ollama.com (`qwen3:4b`, `gemma3:4b` or a newer same-size model, `nomic-embed-text`, `qwen3-embedding:0.6b`); with the owner's go-ahead, pull them. `llama3.1:8b` is already there as the 8B reference
- [x] `backend/scripts/llm_bench.py` (standard library only; no new dependency yet): tokens per second (prompt and generation), time to first token, RAM in use, embedding throughput (chunks per second), on this laptop, with nothing else heavy running
- [x] Choose the **embedding model** (fixes `EMBED_DIM`) and a **default instruction model**; the final per-task choice comes from evals in P2-24
- [x] `.env`: `LLM_MODEL`, `EMBED_MODEL`, `EMBED_DIM`; results in `docs/evals/baseline.md`

**Done (D-067):** `qwen3.5:4b` and `nomic-embed-text` (768) on Ollama 0.40.8.

**Done when:** the numbers are written down and the owner has agreed the default models.

### P2-02 · Phase 2 schema
- [x] Migration per DATA_MODEL: `jobs` (plus `run_after`, `dedupe_key` unique while queued or running, and `lease_until`; D-063), `chunks` (with `vector(EMBED_DIM)`, HNSW and full-text indexes), `radar_queries`, `attachments` (syncable, 50 MB check)
- [x] `edges` and `attachments` join the synced tables (D-045's list grows); the Dexie schema gains them
- [x] Anything new that the plan needs (e.g. a `match` record for research matches, keep/dismiss memory so a dismissed pair is never suggested again) is designed here and written into `DATA_MODEL.md` in the same commit

**Done when:** migrations apply and downgrade cleanly; sync tests cover edges and attachments.

**Done (D-068):** migration `0003`; no new tables were needed for research matches or dismiss memory; the phone's store is version 2.

### P2-03 · Job queue and worker
- [x] Postgres queue: enqueue, claim with `FOR UPDATE SKIP LOCKED`, priorities (10 interactive, 50 post-sync, 100 background), one LLM job at a time; embedding jobs may batch
- [x] Retries per ARCHITECTURE §5: schema-validation failure → one retry with the error, then `parked`; network/timeouts → up to 3 with backoff
- [x] Before claiming LLM jobs, check Ollama (`GET /api/tags`); unreachable → wait with backoff, jobs stay `queued`
- [x] Our own queue (D-063): `dedupe_key` stops duplicate work; an expired `lease_until` returns a crashed worker's job to `queued`; backoff through `run_after`
- [x] `python -m app.worker` and `just worker`; `just serve` and `just dev` start it beside the API with `concurrently` (D-064). The worker owns the Phase 2 schedules (radar, fading suggestions); Windows start-up later
- [x] After a sync push, enqueue processing for rows that just arrived (D-023: `distill_requested` and friends are events)

**Done when:** tests prove priority order, single LLM concurrency, retry → parked, and that nothing is lost when the worker restarts mid-job.

**Done (D-069):** `tests/test_worker.py`. The radar and fade schedules are left as TODOs in the loop for P2-13 and P2-11.

### P2-04 · LLM layer
- [x] `llm/client.py` (one OpenAI-compatible client, base URL and model per task from config), `llm/router.py` (task → provider, model, allow_external)
- [x] **Private content never routes externally**, enforced in `router.py` **with a test** (CLAUDE.md non-negotiable)
- [x] `llm/prompts.py` loads `prompts/<task>/v<N>.md` with front matter; released versions are never edited
- [x] `llm/structured.py`: JSON-schema constrained output (Ollama `format`) → Pydantic validation → one retry
- [x] Every job records `prompt_name`, `prompt_version`, `model`; every stored LLM output is Pydantic-validated
- [x] No LLM call in any request handler: interactive endpoints enqueue and then stream or poll (CLAUDE.md)

**Done when:** a sample task runs end to end through the queue; the private-routing test and a structured-output retry test pass.

**Done (D-070):** `llm_check` ran on the real Ollama via `scripts/llm_smoke.py`; `tests/test_llm.py`. Streaming partial answers for interactive jobs comes with its first user (P2-10, P2-19).

### P2-05 · AI status in the app
- [x] `GET /api/llm/status` (Ollama reachable, queue depth, current job) and `GET /api/jobs?status=`
- [x] The pill's **AI working** state becomes real ("Finding connections…", orbiting dot; D-036); Settings gains the **AI queue** row (SCREENS §14.1)
- [x] AI actions are enabled or disabled by laptop *and* Ollama reachability, always with the inline reason ("Needs the laptop")

**Done when:** stopping Ollama shows the right states on the phone and the laptop, and nothing else changes.

**Done (D-071):** checked in a browser at phone and laptop sizes against a dead Ollama port, then the real one. Still to do on the real phone: stop Ollama on the laptop and look at the pill and Settings (P2-25's phone pass).

### P2-06 · Nodes and edges API, edge sync, wikilinks
- [x] All node types (ARCHITECTURE §3), `GET/POST/PATCH/DELETE /edges`, `POST /edges/{id}/keep` and `/dismiss`, `GET /graph/local/{node_id}?hops=`
- [x] Edges sync like any other row; keep/dismiss work offline
- [x] `[[Title]]` in a body creates `mentions` edges (resolved) and remembers unresolved ones; backlinks come from edges

**Done when:** tests cover the local-graph query (1–2 hops, caps), wikilink resolution and offline keep/dismiss.

**Done (D-072):** mentions are derived on the laptop and the device with the same ids; `tests/test_wikilinks.py`, `tests/test_edges_graph.py`, `frontend/src/lib/wikilinks.test.ts`.

### P2-07 · Ingestion: links and text
- [x] Web extraction (`trafilatura`), plain text and Markdown as is
- [x] Process the unprocessed Phase 1 captures (`metadata.processed = false`, D-022) and every new one after sync
- [x] Link metadata for the capture sheet's preview (title, source, year), filled in on the laptop (SCREENS §3.3)

**Done when:** every Phase 1 capture is processed once, idempotently, with failures parked and visible.

**Done (D-073):** checked on a throwaway database with real links (arXiv, YouTube, Wikipedia, a dead page, a PDF link); your own 2 captures are read when the merged worker first starts.

### P2-08 · Chunker, summaries, embeddings
- [x] Structure-aware chunker per ARCHITECTURE §6: headings → paragraphs → sentences, never mid-sentence, ~600 tokens (400–800), ~12% overlap, `locator` and `seq`; short inputs stay whole. **Must have tests** (CLAUDE.md)
- [x] Map-reduce summaries (≤ 3 sentences per chunk, then a summary of summaries into a `summary` chunk and `nodes.metadata.summary`)
- [x] Embed `content`, `summary` and `research_form` chunks; `embedding_model` recorded

**Done when:** chunker tests cover boundaries, overlap and locators; a long article ends up chunked, summarised and embedded.

**Done (D-074):** `tests/test_chunker.py` (20 invariant tests) and `tests/test_pipeline.py`. The Wikipedia "Ion thruster" article became 31 chunks (404–762 tokens), all summarised and embedded, with a three-sentence summary, in 22 minutes on this laptop.

### P2-09 · PDFs and attachments
- [x] Upload API for attachments (50 MB limit; sha256 de-duplication; files under `DATA_DIR`, never in Postgres)
- [x] The capture sheet's PDF type turns on (it says "Coming in a later phase" today, D-054); offline, the file waits in IndexedDB until it uploads
- [x] `pymupdf` extraction with page numbers as locators; scanned PDFs (no text layer) are parked with "needs OCR"
- [x] "Also save the PDF" for arXiv links (SCREENS §3.3–3.4); big PDFs run at the lowest priority with progress ("Reading page 120 of 400")

**Done when:** a PDF shared offline on the phone arrives, uploads, and is chunked with page numbers.

**Done (D-075):** checked on a throwaway database through the built PWA and its service worker. A 40-page PDF shared while offline opened the sheet ("40 pages · 26 KB"), was saved on the device, uploaded on reconnecting, and became 20 chunks with page locators; its summary ran at priority 200 with "Reading page 7 of 40" in Settings. "Attention Is All You Need" with "Also save the PDF" downloaded its real 2.2 MB PDF and was chunked by page (15 pages, 16 chunks). The real-phone share is for P2-25.

### P2-10 · Hybrid search and chat with notes
- [x] `GET /search?q=&mode=hybrid` (full-text + vector over chunks, merged ranking): built as `POST /search` + `GET /search/{job}`, an interactive job, because the query's embedding is a model call (D-076)
- [x] `POST /chat/notes`: an interactive job (priority 10) that answers from retrieved chunks and **cites the chunks used**; streamed or polled
- [x] Laptop-only, with an "available when your laptop is on" state

**Done when:** an answer cites the right chunks for a hand-made set of questions.

**Done (D-076):** `docs/evals/chat_notes.json` (11 public and made-up sources, 15 questions) on a throwaway database with `qwen3.5:4b`: the right note was among the passages for 15 of 15, and 14 of 15 answers answered and cited it (the miss hedges on "most"); about 50 s per answer on this laptop. Results in `docs/evals/chat_notes-results.md`. "Ask your notes" is a composed panel on the Brain tab.

### P2-11 · Suggested links
- [x] For each new node: nearest neighbours over chunks, an LLM judge (batched) for related / edge type / one-line reason; idea↔source pairs weighted higher (ARCHITECTURE §8)
- [x] Suggested edges with `expires_at = now + 30 days`; untouched ones fade; a dismissed pair is never suggested again
- [x] Keep/dismiss rates per suggestion type, prompt version and model on a small internal stats page

**Done when:** suggestions appear for real captures, and keep/dismiss is counted per prompt version and model.

**Done (D-077):** checked on a throwaway database with real pages, papers and made-up ideas (`docs/evals/link_judge.json`), on `qwen3.5:4b`: 17 suggestions, all within their topic group, all 9 expected pairs found, median 54 s per node. Keep/dismiss is counted per pair type, prompt version and model from the edges' current status, so offline keeps and Undo count; Settings → "Suggestion quality" shows it. Migration `0007`. Your own captures get suggestions from the worker's sweep after the merge.

### P2-12 · Research form for ideas
- [x] Job `research_form` for every idea: core question, 5–15 technical terms, likely arXiv categories, 2–3 search queries; stored as a `research_form` chunk (embedded) and `radar_queries` rows
- [x] Edited by the owner → it becomes theirs (SCREENS §4.8, §6.5)

**Done when:** each existing idea has a research form, and its queries are ready for the radar.

**Done (D-078):** the form lives in `metadata.research_form` (synced, offline); its chunk and radar queries are derived from it. On a throwaway database with 8 casual ideas (`docs/evals/research_form.json`), `qwen3.5:4b` wrote 8 valid forms using 32 of 32 expected terms, and all 24 queries found arXiv papers. Your own idea gets its form from the worker's sweep after the merge. Subfields are free text (the owner's choice), not arXiv codes.

### P2-13 · Research radar
- [x] Nightly (and `POST /radar/run`): arXiv API and Semantic Scholar for papers since `last_run_at`; de-duplicate by arXiv id / DOI; papers become `source` nodes with `status = 'suggested'`
- [x] Embed abstracts, match against research forms, LLM judge with a one-line reason; `GET /radar/matches`
- [x] Respect rate limits (arXiv ~1 request / 3 s), descriptive User-Agent with `RADAR_CONTACT_EMAIL`; optional `SEMANTIC_SCHOLAR_API_KEY`

**Done when:** one nightly run produces matches with reasons for the owner's ideas, within the rate limits.

**Done (D-079):** one nightly run on a throwaway database, for 8 ideas against the real arXiv and Semantic Scholar: 24 queries in 83 s at 3 s apart, 109 new papers, 7 matches with reasons (`docs/evals/radar-results.md`). Semantic Scholar answered 429 without a key, so that run was arXiv only. Your own idea is searched from the first night after the merge (once its research form is written).

### P2-14 · Note / idea page and editor
- [x] Per SCREENS §6: rendered Markdown, research form (collapsed on mobile), Suggested, Linked with backlinks, ⋯ menu (rename, change type, move area, delete with Undo)
- [x] Edit mode is a plain Markdown text area in the same type (SCREENS §6.4); `[[` autocomplete (max 6) from cached titles; unresolved links create a note on tap
- [x] Saves debounced 1 s, locally first

**Done when:** a note can be read, edited, linked and unlinked offline on the phone; screenshots match SCREENS §6.

**Done (D-080):** `/note/$noteId`, read and written on the device only. Checked in a browser at phone size against a throwaway database: read, edited with `[[` completion, kept a suggestion and unlinked while offline (queued for sync), an unresolved link made its note. Screenshots in `artifacts/screens/p2-14/`. The real phone is checked in P2-25. Research matches on the idea page wait for the feed (P2-16).

### P2-15 · Brain graph
- [x] Sigma.js (D-065): node programs for the six shapes, an edge program for dashed suggested links, label backings; the radial layout as tested pure functions with a light collision nudge before first paint (no `d3-force`); a DOM button layer over the nodes for keyboard and screen readers. Ask before adding any `@sigma/*` package
- [x] Per SCREENS §4: opens "Around this" on the newest idea, radial and deterministic, ≤ 12 labelled 1-hop nodes and a "+n more" cluster, ≤ 16 faint 2-hop nodes, suggested nodes at 12 o'clock
- [x] Filters (type, area, time), search, "Everything" view with topic clusters, keyboard and screen-reader access (§4.6)
- [x] Mobile bottom sheet with three snap points; desktop right panel (§4.8)

**Done when:** keep and dismiss work from the graph, offline; the screenshots match the mockups.

### P2-16 · Research matches feed
- [x] Per SCREENS §5: "Research · n new" chip, New / Kept / per-idea filters, match cards (dashed accent), Keep / Dismiss / Open, the end line and the empty states

**Done when:** keeping a paper adds it to the brain linked to its idea, offline-safe.

### P2-17 · Journal: list and editor
- [x] Per SCREENS §9.1–9.2: entries grouped by week, distraction-free editor (Fraunces 20), Markdown shortcuts, saved debounced 1 s and on leave, "{n} words · saved"
- [x] Settings: **Always dark in Journal** (default on, per device; D-030)
- [x] Journal entries are `private` by default

**Done when:** entries can be written offline on the phone and read on the laptop; dark in the journal regardless of theme.

### P2-18 · Journal import
- [x] `POST /ingest/journal-import`: text and Markdown files; dates from the file name (`YYYY-MM-DD*`), a leading heading, or the file's modified time
- [x] Imported entries are private, chunked and embedded; nothing goes into the graph until distilled

**Done when:** the owner's existing journal imports with correct dates and nothing duplicated on re-import.

### P2-19 · Think with me
- [x] Per SCREENS §9.3: one question at a time (`type-companion`), answers indented, about 5 questions then the offer to stop, "Answer, or skip this one…"
- [x] Saved into the entry as a "Thinking" section; hidden while the laptop is offline (design default, confirm)
- [x] Private content stays local (router guard)

**Done when:** a session runs on the phone at this laptop's real speed without blocking typing.

### P2-20 · Distill to brain
- [x] Per SCREENS §9.4: 0–5 proposal cards (Keep / Edit / Drop, Keep all n), kept cards become notes or ideas linked to the entry; "Nothing new to keep from this one. That's fine."
- [x] Offline: "Distill when the laptop's back" queues a `distill_requested` event (D-023, C5); proposals arrive later as suggestion cards on the entry

**Done when:** an offline distill request on the phone produces proposals after reconnecting, and whole transcripts never enter the graph.

### P2-21 · Quick-log mapping and capture suggestions
- [x] Quick logs are mapped to proposed `metric_log` events (`payload.status = 'proposed'`, `payload.source_quick_log`), shown as a suggestion card on Today; one tap confirms; never applied automatically (DATA_MODEL)
- [x] The capture sheet's "Link it to these?" panel (SCREENS §3.5): after an 800 ms pause and 12 characters, up to 3 related items; the sheet never waits
- [x] Proposed logs stay out of history, export and stats until confirmed (D-055, D-056)

**Done when:** "Played guitar for half an hour" proposes "Guitar · 30 min?" on Today and confirming logs it once.

### P2-22 · Tracker sketch
- [x] `POST /trackers/propose`: a structure from a sentence, schema-validated
- [x] SCREENS §7.1–7.2: "Describe it" field, **Sketch it** (disabled offline with "Needs the laptop"), the inline "Sketching your trackers…" line, the dashed sketch, editing, **Keep these {n} trackers**
- [x] Replaces the Phase 1 first-run copy (D-052)

**Done when:** a sentence becomes an editable sketch that keeps as real trackers, with Undo.

### P2-23 · Today's companion note
- [x] The LLM writes the note once a day and after sync from computed facts only (numbers come from SQL, never the LLM); canned lines remain the offline fallback (D-034)
- [x] Never references a missed day, a broken streak or a target not met (SCREENS §2.2)

**Done when:** a week of notes reads as kind, specific and never guilty, and offline still shows a canned line.

### P2-24 · Model evals per task
- [x] `backend/tests/evals/`: ~30 real inputs per task (link judge, research form, distill, quick-log mapping, tracker sketch, chat with notes, companion note) with expected properties
- [x] Run the candidate models; keep the best keep-rate at a tolerable latency on this laptop; results in `docs/evals/`
- [x] Set the per-task routes in config

**Done when:** every LLM task has a recorded eval and a chosen model.

**Done (D-090):** ten tasks, 30–37 cases each, asked the way the worker asks (`backend/tests/evals/`, `backend/scripts/eval.py`; results in `docs/evals/models.md`). `gemma4:e4b` kept as many answers as `qwen3.5:4b` or more on every task but the radar judge, most clearly on Distill (27/30 against 21/30), Think with me (30/30 against 27/30) and tracker sketches (24/30 against 22/30), and is faster on sketches and research forms. So `LLM_MODEL=gemma4:e4b`, with `radar_judge` routed to `qwen3.5:4b`. `llama3.1:8b` never led. The owner's blind sample (`docs/evals/blind-sample.md`) is still to tick.

### P2-25 · Phone pass, screenshot pass, audit
- [x] Offline checklist for the new captures (PDF share, distill queued offline, keep/dismiss offline), as in `docs/SETUP_PHONE.md`
- [x] `playwright-cli` screenshots of every Phase 2 screen and state (360×800, 1280×800, light, dark, plus the AI states); `?loader=off` for page loads
- [x] `web-design-guidelines` audit of the Phase 2 screens; fix what doesn't conflict with the design docs

**Done when:** the checklist passes end to end and the audit's must-fix items are resolved.

**So far (D-091):** 44 screenshots of the gaps (AI paused from P2-18 on) and of the screens later tickets changed; the audit's must-fix items fixed (page headings, a note's title shown twice), the rest in DESIGN_REVIEW. The phone checklist, `docs/SETUP_PHONE.md` §5 (F–J), passed on the owner's phone on 2026-12-01 (laptop-side checks skipped at the owner's request).

---

## Phase 2 gate

50+ notes in the brain (including imported journal entries), at least one research match the owner actually found useful, and more suggested links kept than dismissed (ROADMAP). Then write `PHASE_3_PLAN.md`.
