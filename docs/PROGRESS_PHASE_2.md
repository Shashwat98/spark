# Progress — Phase 2

The status board for **Phase 2** (second brain, journal and research radar). **Read this first in a new session**, after `CLAUDE.md`. `docs/PROGRESS.md` holds Phase 0 and Phase 1, the working notes that apply to every phase (shell quirks, running the app, test hygiene), and the decisions up to D-059.

- Ticket detail and acceptance criteria live in `docs/PHASE_2_PLAN.md`; decisions in `docs/DECISIONS.md`.
- Update this file at the end of every Phase 2 ticket, in the same branch as the ticket.

**Last updated:** 2026-10-31. P2-01 to P2-24 are merged (the last, #55, D-090). **P2-25** is half done on branch `p2-25-phone-audit` (pushed, no PR yet): screenshots and audit fixes are in (D-091); the **real-phone checklist** (`docs/SETUP_PHONE.md` §5) is all that's left, with the owner. Then the **Phase 1 and Phase 2 gates**, then `PHASE_3_PLAN.md`. Start with the briefing below.

---

## Now

| | |
| --- | --- |
| Current phase | **2**, built while the **Phase 1 gate** runs (D-060) |
| Last ticket merged | **P2-24** Model evals per task (PR #55) |
| In review | Nothing (`docs-after-p2-24`, #56, a tracker-only PR, may still be open) |
| In progress | **P2-25** on `p2-25-phone-audit`: screenshots + audit done, phone checklist to run (briefing below) |
| Next | Finish P2-25 → check the gates → write `PHASE_3_PLAN.md` (Phase 3: goal guide) |
| Phase 1 gate | Day 9 of 14 on 2026-10-31 (logging began 2026-10-23, so day 14 is 2026-11-05). A bug found while logging comes before the next Phase 2 ticket |
| Blocked tickets | None. The Phase 2 design defaults are confirmed (D-066) |
| Dev database | Migrated to **`0007_link_suggestions`** (head) |

**Waiting on you:**
0. **The models changed (P2-24, D-090):** `.env` now has `LLM_MODEL=gemma4:e4b` and `LLM_ROUTES={"radar_judge": {"model": "qwen3.5:4b"}}`; restart `just serve` to use them. Tick the blind sample in `docs/evals/blind-sample.md` (71 answers, model names hidden; Claude then runs `scripts/eval.py report`), and look over the new eval sets in `backend/tests/evals/sets/`. If the laptop feels short of memory while the AI works, say so: `gemma4:e4b` commits ~7.7 GB while loaded.
1. **Try Phase 2 on the phone** (restart `just serve` with Ollama running; the worker does the AI work):
   - **Brain** (P2-15): the graph opens on your newest idea; tap to re-centre, drag the sheet, Everything, search with "Ask your notes"; keep or dismiss suggested links (some offline). **Research · n new** (P2-16) shows the radar's papers; Keep / Dismiss / Undo.
   - **Notes** (P2-14): open one from the panel, edit, `[[` links, the research form on ideas.
   - **Journal** (P2-17 to P2-20): write (offline too), **Think with me** (first question ~25 s, then ~10 s), **Distill** (~30 s; offline it says "Distill when the laptop's back").
   - **Today** (P2-21, P2-23): a quick log like "Played guitar for half an hour" becomes "Guitar · 30 min?" (Confirm / Not quite); the companion note becomes Spark's own line about your day (read a seeded week in `docs/evals/companion-notes.md`; the guard's word list is in `backend/app/services/companion.py`).
   - **Capture** (P2-21): type a thought of 12+ characters for "Link it to these?".
   - **Track** (P2-22): "Describe new trackers" → a sketch in ~1 min → Keep / Undo.
   - **Your old journal** (P2-18), once typed up: `just import-journal "<folder>" --dry-run`, then without `--dry-run` (we can do it together).
   - **Optional:** a free Semantic Scholar API key in `.env` (`SEMANTIC_SCHOLAR_API_KEY`); without one the radar is arXiv only.
2. **Look over the eval sets:** `docs/evals/chat_notes.json` (P2-10), `docs/evals/link_judge.json` (P2-11; topic groups and expected pairs) and `docs/evals/research_form.json` (P2-12; casual ideas and the terms a form should use), the radar's first real matches in `docs/evals/radar-results.md` (P2-13), and a week of companion notes in `docs/evals/companion-notes.md` (P2-23). All were drafted by Claude for you to approve or change; P2-24 builds on them.
3. **Log daily** for the Phase 1 gate, some of it offline on the phone; run `just serve` whenever the phone should sync.
4. **When convenient** (not blocking):
   - the screenshots in `artifacts/screens/p2-23/` (Today's note, 20 shots), `artifacts/screens/p2-22/` (the tracker sketch, 49 shots), `artifacts/screens/p2-21/` (quick-log cards and "Link it to these?", 29 shots), `artifacts/screens/p2-20/` (Distill, 68 shots), `artifacts/screens/p2-19/` (Think with me, 69 shots), `artifacts/screens/p2-18/` (journal import, 31 shots), `artifacts/screens/p2-17/` (the journal, 33 shots), `artifacts/screens/p2-16/` (the research feed, 32 shots), `artifacts/screens/p2-15/` (the Brain graph, 31 shots against the two canvas mockups in `design/mockups/`), `artifacts/screens/p2-05/` (AI status), `artifacts/screens/p2-07/` (link preview), `artifacts/screens/p2-09/` (PDF capture, "Also save the PDF", page progress), `artifacts/screens/p2-10/` ("Ask your notes") and `artifacts/screens/p2-11/` ("Suggestion quality"), `artifacts/screens/p2-13/` (the radar in Settings) and `artifacts/screens/p2-14/` (the note page), and what they flag in `docs/DESIGN_REVIEW.md` (D-071, D-073, D-075, D-076, D-077, D-079, D-080, D-081, D-082, D-083, D-084, D-085, D-086, D-087, D-088, D-089);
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
  - D-062: dependencies, each added by its ticket. Added so far: openai, httpx (runtime), pgvector, pyyaml, trafilatura, pymupdf (1.x, D-075); types-pyyaml (dev); react-markdown 10.1.0 (D-080); sigma 3.0.3, graphology 0.26.0, graphology-communities-louvain 2.0.2 (D-081). All of D-062's list is now in. python-multipart isn't needed (D-075).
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
| P2-12 | Research form for ideas | L | ✅ | #40 | D-078; form in `metadata.research_form` (synced, editable offline → yours); chunk and radar queries derived; `chunk_node` queues it, sweep for old ideas; eval 8/8 valid, 32/32 terms |
| P2-13 | Research radar | L | ✅ | #41 | D-079; nightly after 03:00 + "Check for papers now"; arXiv and Semantic Scholar (429 → skipped for the run); papers as suggested sources; `radar_judge`, 1 match per idea per night; real run: 7 matches for 8 ideas |
| P2-14 | Note / idea page and editor | S | ✅ | #42 | D-080; `/note/$noteId` from Dexie only; react-markdown 10.1.0; [[links]] resolved/unresolved, `[[` completion; research form with Edit and Regenerate (synced request); Suggested; Linked both ways with Unlink and "Link to…"; ⋯ sheet; Recent on Brain |
| P2-15 | Brain graph | S | ✅ | #45 | D-081; sigma 3.0.3 with our own shape and dash programs; `lib/graph.ts` twin of `services/graph.py` on 12 shared cases; radial layout as in the mockups (6 o'clock free, labels below); DOM button layer (keyboard, screen readers); Everything with Louvain clusters; mobile sheet (3 snaps), desktop panel and floating card; "Ask your notes" in the search; keep / dismiss offline |
| P2-16 | Research matches feed | S | ✅ | #46 | D-082; `/brain/research` from Dexie; New (every undecided match) / Kept / per idea; Keep makes the paper `active` and the edge `kept`, offline, with Undo even after sync (sync lets a device put a radar paper back); "Research · n new" chip; caption remembers the last check for offline |
| P2-17 | Journal: list and editor | S | ✅ | #47 | D-083; `/journal` grouped by week, `/journal/$entryId` with the note editor in Fraunces 20 (list shortcuts, "{n} words · saved", no tab bar); private entries titled by the date; "Always dark in Journal" (Appearance, per device, on); journal entries now chunked and embedded on the laptop; no AI buttons yet |
| P2-18 | Journal import | L | ✅ | #48 | D-084; `POST /api/ingest/journal-import` (one raw file), Settings → Journal's file picker and `just import-journal <folder> [--dry-run]`; one file one private entry, dated by its name, a first-line date or its modified time; re-import updates by a uuid5 of name and day; chunked and embedded, never linked; readers per file type, ready for OCR later |
| P2-19 | Think with me | S | ✅ | #49 | D-085; one `think_question` job a question (streamed, polled, validated: one question), private so always local; answers written into the entry as sent, a `## Thinking · HH:MM` section a session; the pause after 5 with Keep going / Done; the list's prompt; ~25 s for the first question, 9–12 s after |
| P2-20 | Distill to brain | S | ✅ | #50 | D-086; a synced `distill_requested` event, online or offline; `distill_journal` writes 0–5 suggested notes/ideas linked to the entry and to ≤2 of the 8 closest items; Keep (with Edit) / Drop / Undo offline; kept ones not private and then ingested; the sheet, the entry's panel, the pause's Distill, the rows' meta; ~28 s on this laptop |
| P2-21 | Quick-log mapping and capture suggestions | S | ✅ | #51 | D-087; `map_quick_log` writes ≤3 proposed `metric_log` events (checked like any log, local model); Today's cards, Confirm / Not quite offline with Undo; "Link it to these?" chips from the laptop's search, saved as manual links; ~10 s a mapping |
| P2-22 | Tracker sketch | S | ✅ | #52 | D-088; `POST /trackers/propose` (interactive `sketch_trackers`, checked with the hand-made rules, ≤6 trackers); the sketch kept on the device until Keep; SCREENS §7.2's editing through the sheets' draft mode; Keep in one transaction, Undo brings the sketch back; first run, Today's empty state, "Describe new trackers"; 38–59 s |
| P2-23 | Today's companion note | S | ✅ | #53 | D-089; facts from SQL (what happened only, nothing private); `POST /companion/note` answers at once or queues `companion_note`; a guard against guilt and pressure words and any number not in the facts, retried once then the canned line; cached on the device for the day; a week of real notes in `docs/evals/companion-notes.md`; 11–26 s a note |
| P2-24 | Model evals per task | L | ✅ | #55 | D-090; `backend/tests/evals/` (ten tasks, 30–37 cases, asked as the worker asks, no database) and `scripts/eval.py` (freeze, run, blind, report); `gemma4:e4b` the default, `radar_judge` on `qwen3.5:4b`; results in `docs/evals/models.md`; blind sample to tick |
| P2-25 | Phone pass, screenshot pass, audit | — | 🔄 | | D-091 (draft); 44 screenshots in `artifacts/screens/p2-25/`; fixed: the journal entry's `h1`, Today's heading levels, a note's title shown twice (`bodyWithoutTitle`); four items to DESIGN_REVIEW; phone checklist `SETUP_PHONE.md` §5 still to run |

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

  Released prompts: `llm_check`, `chunk_summary`, `summary_reduce`, `chat_notes`, `link_judge`, `research_form` and `radar_judge` (all v1).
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
- **The research radar** (P2-13, D-079):
  - `app/radar/sources.py` (arXiv and Semantic Scholar searches → `Paper`), `app/services/radar.py` (papers as suggested sources, candidates, matches, status, `settings["radar"]`);
  - handlers `radar_fetch` (no LLM) and `radar_match` (prompt `radar_judge` v1); the worker's `radar_if_due` (every 5 minutes, first chance after 03:00);
  - `POST /api/radar/run`, `GET /api/radar/status`, `GET /api/radar/matches`; `lib/radar.ts` and Settings' "Research radar" section;
  - `ingest.fetch` takes extra headers and raises `RateLimited` (429); `SEMANTIC_SCHOLAR_API_KEY` (optional).
- **The note / idea page** (P2-14, D-080):
  - `features/note/` (`NotePage`, `NoteBody`, `NoteEditor`, `ResearchFormPanel`, `SuggestionCard`, `LinkedSection`, `NoteMenu`, `actions.ts`), route `/note/$noteId` (`?edit=1`);
  - `lib/notes.ts` (`linkedGroups`, `suggestionsFor`, `titleMap`, `completionAt`, captions), `withWikilinkHrefs` and the exported `resolveTitles` in `lib/wikilinks.ts`, `requestNewResearchForm` in `lib/researchForm.ts`;
  - `components/NodeShape.tsx` (the six shapes), the `type-page` utility, `features/brain/RecentNotes.tsx`; "Ask your notes" citations open their notes;
  - on the laptop: `metadata.research_form_requested` (sync's `DeviceMetadata`, `research_forms.accept_request`).
- **The Brain graph** (P2-15, D-081):
  - `lib/graph.ts` (the device twin of `services/graph.py`: `localGraph`, `defaultCenter`, `edgesByNode`), tested with the backend on `lib/graph.cases.json` (`backend/tests/test_graph_cases.py`);
  - `lib/graphLayout.ts` (pure: `radialLayout`, `ringSlots`, `nudge`, `communities`, `overviewLayout`, `clusterLabel`);
  - `features/brain/`: `BrainPage` (`/brain?node=&view=everything`), `useBrain` (Dexie rows → scenes), `state` (search params, filters and the last node per device), `logic` (search ranking, sheet snaps), `Toolbar` (`ScopeSwitch`, `FilterChips`), `BrainSearch` (field, full-screen search, "Ask your notes"), `NodePanel`, `PanelLinked`, `GraphSheet`, `Legend`;
  - `features/brain/graph/`: `programs.ts` (`NodeShapeProgram`, `EdgeDashProgram`), `GraphCanvas.tsx` (lazy; sigma, tweens, the DOM button layer, keyboard), `scene.ts`, `palette.ts`;
  - `keepWithUndo` / `dismissWithUndo` in `features/note/actions.ts`; `features/brain/RecentNotes.tsx` is gone; `ComingLater` no longer covers Brain.
- **The research feed** (P2-16, D-082):
  - `lib/research.ts` (`researchMatches`, `keepMatch` / `unkeepMatch` / `dismissMatch`, captions, the remembered last check); `features/research/` (`ResearchPage` at `/brain/research`, `useResearch`); `features/brain/ResearchChip.tsx`;
  - on the laptop, `check_status(…, radar_paper=)` in `services/nodes.py`, called by sync: a device may set a radar paper back to `suggested`.
- **The journal** (P2-17, D-083):
  - `lib/journal.ts` (titles, week groups, words, `continueList`, `createEntry`, the "Always dark" setting, `inJournal`); `forceTheme` in `lib/theme.ts`; the shell forces dark in the Journal tab and hides the phone's tab bar in the editor;
  - `features/journal/JournalPage.tsx` (`JournalPage`, `EntryPage`); `NoteEditor`'s `journal` mode; Settings → Appearance's switch;
  - on the laptop, `journal_entry` is in `CAPTURE_TYPES` (`services/jobs.py`).
- **Journal import** (P2-18, D-084):
  - `app/ingest/journal.py` (pure: `READERS`, dates from the name, a first line or the modified time, titles, ids); `services/journal_import.py` (`import_file`, dry run); `api/ingest.py` (`POST /ingest/journal-import`, raw body, 2 MB);
  - `backend/scripts/import_journal.py` (`just import-journal`); `lib/journalImport.ts` and `features/settings/JournalImport.tsx`; `whenOf` in `lib/journal.ts` (no invented times, the year for other years).
- **Think with me** (P2-19, D-085):
  - `worker/tasks/think_question.py` (`ThinkQuestion`, `latest`, the opener), `prompts/think_question/v1.md`, `api/journal.py` (`POST /journal/think`, `GET /journal/think/{id}`), `schemas/journal.py`;
  - `lib/think.ts` (`askNext`, `useQuestion`, `withTurn`, `lastLine`, `offerPause`, `hasThinking`), `features/journal/ThinkWithMe.tsx`, `features/journal/actions.ts` (`saveTurn`), `?think=1` on the entry (`features/journal/search.ts`); `NoteEditor`'s `action` slot.
- **Distill** (P2-20, D-086):
  - `services/distill.py` (`neighbours`, `save`, ids, `is_proposal`), `worker/tasks/distill_journal.py` (`Distillation`, `checked_against`), `prompts/distill_journal/v1.md`; `distill_requested` accepted in `services/events.py`; `jobs_for` reads a proposal once kept, and the sweep skips ones waiting;
  - `lib/distill.ts` (`distillInputs`, `distillState`, `requestDistill`, keep/drop/restore, `proposalsLine`, `entryMeta`), `features/journal/DistillSheet.tsx`, the entry's `ProposalsWaiting` panel in `JournalPage.tsx`.
- **Quick-log mapping and capture suggestions** (P2-21, D-087):
  - `services/quick_logs.py` (`metrics_for`, `as_log_value`, `propose`), `worker/tasks/map_quick_log.py` (`QuickLogMapping`, `checked_against`), `prompts/map_quick_log/v1.md`; `events.check_value` is public;
  - `lib/quickLogs.ts` (`proposedLogs`, `proposalLabel`, `confirmLog`, `dismissLog`), `features/today/ProposedLogs.tsx`; `lib/related.ts` (`relatedQuery`, `findRelated`, `useRelated`) and the sheet's `RelatedPanel`; the draft's `links`, linked on save.
- **The tracker sketch** (P2-22, D-088):
  - `services/sketch.py` (`Drafted`, `stored`), `schemas/sketch.py`, `worker/tasks/sketch_trackers.py`, `prompts/sketch_trackers/v1.md`, `POST /trackers/propose` and `GET /trackers/propose/{job_id}` in `api/tracking.py`;
  - `lib/sketch.ts` (the device store, editing helpers, `keepSketch` / `unkeepSketch`), `features/track/Sketch.tsx` (`DescribeForm`, `SketchPage` at `/track/sketch`), `features/track/useSketchJob.ts`; the sheets' draft mode (`Draft<T>` in `features/track/sheets.tsx`).
- **Today's companion note** (P2-23, D-089):
  - `services/companion.py` (`facts`, `facts_text`, `check_note`, `fresh`, `gave_up`), `worker/tasks/companion_note.py`, `prompts/companion_note/v1.md`, `api/companion.py`; `scripts/companion_eval.py` (a week on the real model, throwaway database);
  - `lib/companionNote.ts` (`refreshNote`, `cachedNote`) and `features/today/companion.ts` (`noteFor`: welcome back → the day's note → canned).
- **Model evals** (P2-24, D-090):
  - `tests/evals/harness.py` (`Task`, `run_case`, `Result`) and `tests/evals/tasks.py` (ten tasks, built with each handler's own helpers and validators); `tests/evals/sets/*.json` (four frozen from a throwaway database, the rest drafted); `tests/evals/corpus/` (the chat, link and research-form corpora, moved from `docs/evals/`); `tests/evals/test_eval_sets.py`;
  - `scripts/eval.py` (`freeze links-chat|radar`, `run --task --model [--subset]`, `blind`, `report`); answers in `docs/evals/runs/<task>/<model>.jsonl`, the report in `docs/evals/models.md`, the blind sample in `docs/evals/blind-sample.md` (key: `blind-key.json`).
- **The P2-25 pass** (D-091): `bodyWithoutTitle` in `lib/notes.ts` (the note page reads a body without a first line that repeats its title); the journal entry's date is its `h1`; Today's tracker panels are `h2`; `docs/SETUP_PHONE.md` §5 (the Phase 2 phone checklist F–J); `artifacts/shoot-p2-25.js` and `artifacts/audit-p2-25.js` (not committed: the screenshot pass and the DOM probe, run with `playwright-cli run-code --filename`).
- **Scripts:**
  - `backend/scripts/radar_eval.py`: one real radar run for the research-form eval's ideas (`_e2e` only);
  - `backend/scripts/research_form_eval.py`: the research-form eval (`_e2e` only; asks arXiv about each query);
  - `backend/scripts/chat_eval.py`: the chat-with-notes eval (throwaway `_e2e` database only);
  - `backend/scripts/link_eval.py`: the suggested-links eval (`_e2e` only; `--rejudge`, `--rescore`);
  - `backend/scripts/llm_bench.py`: the model benchmark;
  - `scripts/llm_smoke.py`: one real `llm_check` through the queue;
  - `scripts/release_prompts.py`: pins new prompt files.
- **Tests:** 676 backend, 509 frontend (P2-25 so far).

---

## Follow-ups and known risks (Phase 2)

1. **Reference lists in summaries (P2-08).** A page's "References" or "External links" sections are chunked, summarised and embedded like the rest, and can colour the document summary ("also includes a bibliography"). PDFs too: "Attention Is All You Need" ends in four bibliography chunks (D-075). Consider dropping such sections before chunking (D-074).
2. **Summaries are slow:** ~41 s per chunk on this laptop, so a 400-page PDF takes ~4½ hours (D-074). A big PDF's summary runs at priority 200 in 2-minute slices (D-075) and yields to a waiting question before its next chunk (D-076), so a question waits for one chunk at most (~40 s) on top of its own ~50 s.
3. **Link preview quirks (D-073):** Wikipedia's site shows as its publisher ("Wikimedia Foundation, Inc."), and its year is the article's first date. Both are flagged in DESIGN_REVIEW.
4. **Composed copy awaiting review:** the AI queue lines and job names (D-071), and the link preview card (D-073), in DESIGN_REVIEW.
5. **The real-phone AI check** (quit Ollama → "Synced · AI paused") hasn't been done on the phone yet; P2-25 repeats it.
6. ~~Keep/dismiss stats~~: done (D-077), read from the edges' current status rather than counted in `set_status`.
7. ~~The radar schedule~~: done (D-079); fading needed no schedule (D-077).
8. **Partial answers** stream into the job row and the app polls (D-076); Think with me reuses it (D-085).
9. **PDF leftovers (D-075):** the phone's page count is only a best guess (compressed PDFs show the size only); a tombstoned attachment keeps its file; nothing opens a saved PDF yet (SCREENS §5.3's "opens the local copy" comes with P2-16); the real-phone share is checked in P2-25.
10. **Chat with notes (D-076):** the model hedges on "most" or "first" questions (eval question 2); bibliography chunks can be retrieved; only the last question is kept, for this visit; journal entries are chunked since P2-17. Search has no screen yet (P2-15's graph search).
11. **Suggested links (D-077):** reasons sometimes say "This item" (a `link_judge` v2 can fix it); Wikipedia titles keep " - Wikipedia"; a node re-embedded while its `link_suggest` runs isn't judged again until its next edit; suggestions show nowhere yet (P2-14, P2-15 use `isLiveSuggestion`).
12. **Research forms (D-078):** the model sometimes adds terms the idea doesn't say; Regenerate and the form's display come with P2-14; the eval's any-word arXiv search is noisy, so P2-13 should search more precisely.
13. **The radar (D-079):** Semantic Scholar answers 429 without a key (arXiv only until a key is set); the OR'd arXiv search finds loosely related papers that the embedding filters; one match per idea per night is a quiet start, now worth revisiting with the feed in use (P2-16); a kept paper isn't read further (no PDF, no chunk beyond its abstract), so Open ↗ always goes to the web.
14. **The note page (D-080):** research matches don't show on the idea page yet (P2-16 decides how keeping a paper is undone); Regenerate's Undo only works before the request syncs; journal entries will want their own tab (P2-17); the `web-design-guidelines` audit of the Phase 2 screens is P2-25's.
15. **The Brain graph (D-081):** unkept research matches don't show in the graph or on the idea page (the feed is their home, D-082; kept papers do show); Area filters are multi-select on the device but single on `/api/graph/local` (unused by the app); a kept suggestion slides to its type's place rather than staying at 12 o'clock; at 800 px tall the bottom of the ring sits under the Default sheet; with only two neighbours the ring looks lopsided; WebGL can't run in Vitest, so the canvas is checked in the browser only (the layout, scene and keep / dismiss are unit-tested). The questions are in DESIGN_REVIEW.
24. **Model evals (D-090):** `gemma4:e4b` commits ~7.7 GB while loaded (1.9 GB of RAM was left free with Docker off), so watch the laptop during the gate; link judge and chat moved to it on a 10-case tie, not a full set; the radar judge often picks a loosely related paper on a quiet night (both models), worth a `radar_judge` v2 or a higher bar; chat hedges when the passage answers; sketches name metrics by type and use one-day "days" for "weekly" (a `sketch_trackers` v2); quick logs invent durations; the link set's topic groups are lenient (neighbouring groups count as related); the blind sample is still to tick.
23. **Today's note (D-089):** the model sometimes puts this week's counts on the wrong day (the guard checks numbers exist, not what they belong to); the facts use the laptop's time zone; the note is one per day on the laptop, so two devices share it; a note can only change on a sync or a reopen, not live; quality across many weeks isn't measured yet (P2-24).
22. **The tracker sketch (D-088):** the sketch lives on one device (another device doesn't see it); a sketch job that fails twice is parked, and the device says so; the model sometimes names a metric by its type ("Duration") or uses "days" with one day instead of "weekly"; in the sketch, metrics and trackers can't be reordered (they can on Track after keeping); sketch quality isn't measured yet (P2-24).
21. **Quick logs and capture suggestions (D-087):** the mapping waits behind other queued work at priority 50 (in the real run the card took 55 s while the worker read new notes, 23 s otherwise); a quick log edited after it was read isn't read again; the shared paper's "Matches your idea" card (SCREENS §3.5) and "Not related" on chips are still to build; chips for a Link come only from a shared title (a typed URL isn't searched); mapping quality isn't measured yet (P2-24).
20. **Distill (D-086):** a second Distill while one is queued shares the first job (it's deduped per entry), which reads the entry when it runs; the "pending" check compares the device's clock with the laptop's; proposals don't fade (unlike link suggestions); editing a kept proposal happens on its note page; proposal quality isn't measured yet (P2-24).
19. **Think with me (D-085):** a session lives in the page: leaving mid-session keeps the answers (they're in the entry) but not the unanswered question; the quote is the entry's last line, so after a session it's your last answer; the prompt has no companion-facts block yet (no confirmed facts exist); the questions are only checked for shape, not quality (P2-24's evals).
18. **Journal import (D-084):** the real import of the owner's journal is still to do, once it's typed up (a dry run first, with the owner); a first line is a date only with a written year ("# 14 March" alone isn't); the time zone is the laptop's; an edit made in Spark to an imported entry is overwritten if the file changes and is imported again; handwriting (OCR) is a `TODO(phase-N)` reader.
17. **The journal (D-083):** an entry's title is fixed to its date (no rename in the editor); typing "- " after a continued "- " doubles the marker (Markdown reads it as a nested list); the rows' meta ("Thought it through with Spark", "{n} notes kept", "Not distilled") waits for P2-19 / P2-20; journal entries are never suggested as links (D-077), so they reach the graph only by hand-made links or mentions.
16. **The research feed (D-082):** nothing marks a match as seen; a match that fades after 30 days untouched leaves New without a trace; the per-idea filter lists only ideas with matches.

---

## Next-session briefing: finish P2-25, the gates, then Phase 3

**Where things stand:** branch `p2-25-phone-audit` holds three commits on top of `docs-after-p2-24` (#56): the audit fixes, D-091, DESIGN_REVIEW's P2-25 items, and `SETUP_PHONE.md` §5. Lint and tests passed after the fixes. Nothing about the phone has been run yet.

**1. Finish P2-25 (with the owner, ~20 minutes):**
- Merge or rebase onto `main` once #56 is merged (#56 only touches the tracker).
- The owner restarts `just serve` with Ollama running (`gemma4:e4b` since D-090), with a small PDF on the phone.
- Walk `docs/SETUP_PHONE.md` §5 F–J: a PDF share offline, Distill queued offline, keep/dismiss offline, a quick log offline, quitting Ollama for "Synced · AI paused". Check the laptop side of each from the **dev** database (read only), then make sure the test items are deleted (tombstoned) at the end: it holds the owner's real data.
- Add the results to D-091 (and anything that broke as a fix or a follow-up), tick the plan's first box, update this file, `just lint` + `just test`, push, open the PR, add its number here before CI, wait for both jobs.

**2. The gates** (PHASE_2_PLAN, "Phase 2 gate"; D-060):
- **Phase 1:** 14 of 14 days logged since 2026-10-23 (day 14 is 2026-11-05). Check from the dev database, read only, with the owner.
- **Phase 2:** 50+ notes in the brain (journal entries count, so the journal import, P2-18, helps); at least one research match the owner found useful; more suggested links kept than dismissed (Settings → Suggestion quality, `GET /api/links/stats`). The Phase 2 gate can't pass before Phase 1's.
- If a gate isn't met, say what's missing; don't build Phase 3 meanwhile (ROADMAP; D-060 was for Phase 2 only).

**3. Then Phase 3 (goal guide):** read `docs/ROADMAP.md` §Phase 3, PRODUCT, ARCHITECTURE, DATA_MODEL and DESIGN_REVIEW (the goals list isn't designed yet); draft `docs/PHASE_3_PLAN.md` the way `PHASE_2_PLAN.md` was (decisions to settle first, then tickets with a build order), ask the owner the open questions, record answers as D-entries; start `docs/PROGRESS_PHASE_3.md` as the new tracker and point CLAUDE.md's "Current phase" at it.

**Owner items still open** (see "Waiting on you" above): tick the blind sample (`docs/evals/blind-sample.md`), approve the eval sets, the DESIGN_REVIEW items from D-071 to D-091, the journal import of the owner's own journal.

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
- **The Brain graph in a browser (P2-15):** WebGL only runs in a real browser, so check the canvas with `playwright-cli` (Vitest covers the layout, scene and keep / dismiss). `/brain?node=<id>` centres on a node; `localStorage["spark.loaderOnOpen"] = "off"` keeps the loader away after the URL changes. P2-15 seeded the mockups' brain (an idea, a topic, a paper, a note, a journal entry, a suggestion, 2-hop notes and a second cluster) straight into `spark_e2e` with the models.
- **Seeding a brain for screenshots:** a short script that calls `services.nodes.create_node` (so wikilinks resolve) and adds `Edge` rows (kept, manual, suggested with a reason) on `spark_e2e`, then sign a browser in on :5175 and `window.spark.sync.syncNow()` pulls it onto the device. P2-14's walk-through drove the page with `playwright-cli run-code` (Edit, `[[`, the ⋯ sheet, `setOffline(true)` for Keep and Unlink).
- **The radar run:** `backend/scripts/radar_eval.py` (with `DATABASE_URL` on `spark_e2e` and a scratch `DATA_DIR`) seeds the research-form eval's ideas, writes their forms, queues the radar as the worker does at night and runs it against the real arXiv and Semantic Scholar (~20 minutes), writing `docs/evals/radar-results.md`. `--match-only` judges again without searching. A second real run the same day finds the same papers already stored.
- **The research-form eval:** `backend/scripts/research_form_eval.py` seeds `docs/evals/research_form.json`, writes the forms (~5 minutes) and asks arXiv about every query (3 s apart, retried once), writing `docs/evals/research_form-results.md`. `--rewrite` forgets the forms first; `--rescore` only asks arXiv again.
- **The link eval:** `backend/scripts/link_eval.py` seeds the chat corpus plus `docs/evals/link_judge.json`, processes it and runs the real judge (~20 minutes), writing `docs/evals/link_judge-results.md`. `--rejudge` forgets the verdicts first; `--rescore` rewrites the report from stored verdicts (the summary applies the thresholds as built, so threshold changes need no model calls).
- **The chat eval:** `backend/scripts/chat_eval.py` (with `DATABASE_URL` on `spark_e2e`) seeds `docs/evals/chat_notes.json`, processes it (no summaries) and asks every question, writing `docs/evals/chat_notes-results.md`. `--ask-only` skips seeding; `--rescore` scores the stored answers without asking again. A full run is ~15 minutes on this laptop. Run Python with `-u` so its progress shows in the log.
- **Testing PDFs:** make them with pymupdf (`page.insert_textbox`); `tests/test_pdf.py` has `make_pdf`, `book` and `scanned`. For the share target, use the built PWA (`app.serve` on :8001 against `spark_e2e`), let the service worker take control, go offline, `fetch("/share-target", {method: "POST", body: formData})`, then open "/". Playwright can't pass a buffer over 50 MB to `setInputFiles`; build the file in the page with `DataTransfer` instead.
- **Signing a test browser in:** never let the generated login code reach the output. `playwright-cli run-code` echoes the code it ran, so filter its output to the result line only (P2-09 leaked the token that way).
- **Screenshot passes (P2-25):** seed a throwaway `spark_e2e` with a script that uses the services (`create_node`, `distill.save`, `quick_logs.propose`, `companion.save`) so ids and links are real; run an API on :8001 and Vite on :5175 (`SPARK_API=http://127.0.0.1:8001`); sign in with a generated script that reads the token and prints only the status; then `playwright-cli run-code --filename=artifacts/shoot-p2-25.js`. Drop `spark_e2e` and free :8001/:5175 afterwards.
- **Model evals (P2-24):** `uv run python -u scripts/eval.py run --task <task|a,b|all> --model <model> [--subset]` from `backend/` needs only Ollama (no database); it resumes where it stopped. `report` rescores stored answers with the current properties. Keep the laptop awake for long runs: one case stalled 5½ hours when it slept. Rebuilding a frozen set (`freeze links-chat`, ~5 min; `freeze radar`, ~40 min with real arXiv) needs `DATABASE_URL` on `spark_e2e` and a scratch `DATA_DIR`. A new prompt version or model: run its task on the full set and compare in `models.md` before changing a route.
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
| D-079 | The research radar: nightly after 03:00 + Settings' "Check for papers now"; arXiv and Semantic Scholar (429 → skipped for the run); papers as suggested sources (uuid5 ids); `radar_judge`, a pair judged once, 1 match per idea per night |
| D-080 | The note / idea page: `/note/$noteId` from Dexie only; react-markdown 10.1.0; wikilinks resolved and not; `[[` completion; Regenerate as a synced request; sources on the same page; research matches left to the feed; Recent on Brain |
| D-081 | The Brain graph: sigma 3.0.3 with our own programs; a device twin of the local graph on shared cases; the mockups' radial layout; a DOM button layer; Louvain clusters; "Ask your notes" in the search, Recent gone |
| D-082 | The research feed: `/brain/research` from Dexie; New = every undecided match; Keep brings the paper in, offline; Undo even after sync (a device may put back a radar paper); the chip; the remembered last check |
| D-083 | The journal: the note editor in Fraunces 20 with list shortcuts; titles from the date; "Always dark in Journal" for the Journal tab; no AI buttons yet; journal entries chunked and embedded |
| D-084 | Journal import: the API, Settings' picker and `just import-journal`; one file one private entry, dated by its name, a first-line date or its modified time; re-import updates (uuid5 of name and day); never linked; readers per file type for OCR later |
| D-085 | Think with me: one `think_question` job a question, streamed and validated, always local; answers saved into the entry as sent, a "Thinking" section a session; pause after 5 (Keep going / Done); the list's prompt |
| D-086 | Distill: one path (a synced event); proposals as suggested notes/ideas linked to the entry and ≤2 close items; Keep/Edit/Drop/Undo offline; kept ones not private; the sheet, the entry's panel, the pause's Distill |
| D-087 | Quick logs: the laptop writes ≤3 proposed `metric_log` events (checked like any log); Today's Confirm / Not quite; "Link it to these?" chips from the laptop's search, saved as manual links |
| D-088 | The tracker sketch: an interactive job, kept on the device until Keep; checked with the hand-made rules, ≤6 trackers; SCREENS §7.2 editing through the sheets' draft mode; Keep in one transaction, Undo restores the sketch |
| D-089 | Today's note: facts from SQL (what happened, nothing private); asked by the device and cached for the day; rewritten when facts change, at most every 2 h; a guard against guilt/pressure words and numbers not in the facts; retry once, then the canned line |
| D-090 | Model evals per task: a harness asking as the worker asks, inputs frozen from a throwaway database; `gemma4:e4b` the default, `radar_judge` on `qwen3.5:4b`; blind sample for the owner |
| D-091 | The Phase 2 screenshot pass and audit: gaps and changed screens shot; page headings and a note's repeated title fixed; four items to DESIGN_REVIEW; phone checklist `SETUP_PHONE.md` §5 (results to add) |
