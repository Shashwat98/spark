# Data Model

All data lives in one Postgres 16 database with pgvector. Every module reads and writes these tables; modules never call each other directly.

This file is the reference. Alembic migrations are the source of truth for the actual schema; **update this file in the same change as any migration.**

---

## Conventions

**Syncable tables** (anything the phone can create or edit offline) all carry the same columns:

| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` | **Generated on the client** (UUIDv7 preferred for time ordering). Never server-generated for syncable rows. |
| `created_at` | `timestamptz` | Client time of creation. |
| `updated_at` | `timestamptz` | Client time of last edit. Used for last-write-wins. |
| `deleted_at` | `timestamptz null` | Tombstone. Rows are never hard-deleted while sync exists. |
| `server_seq` | `bigint` | Assigned by the server on every insert/update from a single global sequence. The pull cursor. Implemented as the `server_seq` sequence plus a `BEFORE INSERT OR UPDATE` trigger (`set_server_seq()`) on every syncable table, so no code path can skip it and a client-sent value is always overwritten. The trigger first takes a transaction-scoped advisory lock (migration `0002`), so writes to syncable tables commit in `server_seq` order and a pull cursor never skips a row. |
| `origin_device` | `text` | `web`, `phone`, or a device id. For debugging sync. |

Syncable tables: `areas`, `trackers`, `metrics`, `tasks`, `events`, `nodes`, `edges`, `companion_facts`, `attachments`, `calendar_events`. Synced so far: the Phase 1 six plus `edges` and `attachments` (P2-02, D-068) and `calendar_events` (P3-01); `companion_facts` joins in Phase 4.
**Pulled only** (syncable columns, but only the laptop writes them; a device's push is refused, tombstones included): `calendar_events` (P3-01, D-097).
Server-only tables (never synced, phone never writes): `calendar_sync`, `google_auth`, `chunks`, `extracts`, `jobs`, `link_suggestions`, `radar_queries`, `sync_conflicts`, `settings`.

**Enums** are Postgres enums or `text` with a check constraint; prefer `text + check` so adding values is a cheap migration.

---

## Tracking

```sql
areas (
  id uuid pk, name text not null, colour text, icon text,
  gamified boolean not null default true,
  sort_order int, archived_at timestamptz null,
  -- syncable columns
)

trackers (
  id uuid pk, area_id uuid not null references areas,
  name text not null, description text,
  cadence text not null default 'daily' check (cadence in ('daily','weekly','days','whenever')),
  cadence_days smallint[] null,   -- ISO weekdays 1–7: one day for 'weekly', the chosen days for 'days', null otherwise (D-025)
  sort_order int, archived_at timestamptz null,
  -- syncable columns
)

metrics (
  id uuid pk, tracker_id uuid not null references trackers,
  name text not null,
  type text not null check (type in ('boolean','number','scale','duration','choice','text')),
  unit text,                    -- for number: 'km', 'pages', 'g' ...
  options jsonb,                -- per-type settings; see the table below (D-027)
  target jsonb,                 -- optional: {"value": 30, "per": "day", "direction": "at_least"}
  version int not null default 1,
  supersedes uuid null references metrics,   -- set when a type change creates a new version
  sort_order int, archived_at timestamptz null,
  -- syncable columns
)
```

`metrics.options` by type (validated by Pydantic, not the DB; D-027):

| type | options |
| --- | --- |
| number | `{"step": 0.5}` (default 0.5 when the unit is hours, else 1) |
| duration | `{"quick_minutes": [15, 30, 45]}` (default 15 / 30 / 45; "Other" is always offered) |
| scale | `{"labels": {"1": "drained", "5": "great"}}` (optional; scale is always 1–5, drawn as moon phases; D-021) |
| choice | `{"choices": ["rice", "roti", "none"]}` (2–6 options) |
| boolean, text | none |

Rules:
- Tracker cadence: `cadence_days` is required (exactly one day) for `weekly`, required (one or more days) for `days`, and null for `daily` and `whenever`. Enforced by check constraints, which also limit the days to ISO 1–7.
- Today shows trackers due that day in `sort_order`; the first 6 are panels, the rest and all `whenever` trackers sit behind "Log more" (D-026).
- A metric's `type` is **immutable**. Changing type = archive the old metric, create a new one with `supersedes` pointing at it and `version + 1`. Charts follow the `supersedes` chain.
- Renaming, re-unit-ing (with a note), reordering and archiving are ordinary edits.

## Events (the time series)

```sql
events (
  id uuid pk,
  ts timestamptz not null,               -- when it happened (user can backdate)
  kind text not null check (kind in (
    'metric_log','quick_log','task_done','task_skipped',
    'journal_saved','plan_committed','plan_adjusted',
    'suggestion_kept','suggestion_dismissed','review_completed',
    'distill_requested')),             -- "do this when the laptop is back" actions are events (D-023)
  metric_id uuid null references metrics,
  node_id uuid null references nodes,
  task_id uuid null references tasks,
  value_num double precision null,       -- boolean (0/1), number, scale, duration (seconds)
  value_text text null,                  -- choice, text, quick_log raw text
  payload jsonb not null default '{}',   -- anything else; e.g. quick_log mapping result
  -- syncable columns
)
create index on events (metric_id, ts);
create index on events (kind, ts);
```

Rules:
- `plan_committed` and `plan_adjusted` (P3-02, D-100): `node_id` is the goal, `payload` is exactly `{plan_version}`, nothing else. Their id is a uuid5 of (kind, goal, version), so a plan version is recorded once.
- Events are **append-only** in normal use. Correcting a log is an edit (LWW) and is rare; deleting is a tombstone.
- A `quick_log` attached to a tracker in the capture sheet stores `payload.tracker_id` (D-028).
- `quick_log` events store the raw text immediately. The LLM mapping (Phase 2) writes proposed `metric_log` events with `payload.source_quick_log = <id>` and `payload.status = 'proposed'` until confirmed. As built (P2-21, D-087): the laptop writes them (id = uuid5 of the quick log and the metric; `ts` = the quick log's; at most three, one per metric; the quick log's tracker's metrics when one was picked, else all live ones; each value checked like any log). The device confirms by setting `payload.status = 'confirmed'` (the same row, an edit) or drops it with a tombstone. A quick log with any proposal, even a dropped one, isn't read again. Proposed logs are left out of Today, history, stats and the export.

## Tasks

```sql
tasks (
  id uuid pk, title text not null, notes text,
  area_id uuid null references areas,
  goal_id uuid null references nodes,      -- node of type 'goal'
  due_date date null,                      -- one-off tasks
  starts_on date null,                     -- recurring tasks: first occurrence (the rrule's DTSTART; D-029)
  rrule text null,                         -- RFC 5545 recurrence, e.g. 'FREQ=WEEKLY;BYDAY=MO,WE,FR'
  est_minutes int null,
  start_time time null,                    -- optional time of day (P3-01, D-098g); needs due_date or rrule
  exceptions jsonb null,                   -- one-day changes to a repeating task (P3-14, below); needs rrule
  calendar jsonb null,                     -- the laptop's link to the task's Google event (P3-12, below)
  status text not null default 'open' check (status in ('open','done','archived')),
  -- syncable columns
  check (start_time is null or due_date is not null or rrule is not null)
)
```

- **`start_time`** is kept to the minute and has no time zone (the laptop's, like Today). A timed task, live, open and not paused, goes to the Spark calendar in Google (P3-12); its length is `est_minutes` (30 min when unset).
- **`calendar`** is server-owned: sync ignores it from devices (`SERVER_OWNED_FIELDS`), and devices read it to know the task is in Google. Writing it never touches `updated_at` (it isn't an edit). Its keys (P3-12, D-112):
  - `calendar_id`, `event_id`, `etag`, `synced_at`: the event in the Spark calendar as last seen. A link to a Spark calendar that has since been replaced is ignored.
  - `sent`: what both sides last agreed on, `{title, day, at, minutes, rule, zone}`. Comparing each side with it tells who changed what.
  - `ended: true`: a series that was ended because its task was paused, done or untimed. Its past stays in Google.

  - `days` (P3-14, D-114): the one-day changes both sides last agreed on, in the shape of `exceptions`.
- **`exceptions`** (P3-14, D-114) holds "This one" changes: `{original day: {skip, day, start_time, est_minutes}}`. The key is the day the rule gives the occurrence, which is also its `payload.occurrence_date` and its identity in Google. A skipped one has only `skip: true`; otherwise `day` is where it went, and a null `start_time` ("HH:MM") or `est_minutes` means the task's own. An entry whose day the rule doesn't have does nothing. `occurs_on` is the rule alone; `occurrences_on` is what's really on a day (`services/tasks.py`, `lib/recurrence.ts`). Like any field, the whole map is last-write-wins.

Recurring tasks don't spawn rows per occurrence; completion of an occurrence is a `task_done` event with `payload.occurrence_date`.

"Still open" on Today lists earlier unfinished **one-off** tasks only. A recurring occurrence that wasn't done isn't carried over; the task appears again on its next day (D-029).

> Note: the product spec says "tasks are nodes". In practice tasks get their own table for clean due-date and recurrence queries. A task becomes visible in the graph through its `goal_id`/`area_id`, not as a node.

## Knowledge graph

```sql
nodes (
  id uuid pk,
  type text not null check (type in (
    'note','source','idea','topic','person',
    'goal','milestone','target',
    'journal_entry','review')),
  title text not null,
  body text,                               -- markdown
  metadata jsonb not null default '{}',    -- type-specific; see below
  area_id uuid null references areas,
  private boolean not null default false,  -- journal entries default true
  source_url text null,
  status text not null default 'active' check (status in ('active','suggested','archived')),
  -- syncable columns
)

edges (
  id uuid pk,
  src uuid not null references nodes, dst uuid not null references nodes,
  type text not null check (type in (
    'relates_to','derived_from','supports_goal','part_of','mentions','contradicts','extends')),
  status text not null default 'manual' check (status in ('manual','suggested','kept','dismissed')),
  reason text,                             -- the LLM's one-line why, for suggestions
  score real,                              -- similarity / judge score
  expires_at timestamptz null,             -- suggested edges fade after 30 days if untouched
  -- syncable columns
)
create unique index on edges (src, dst, type) where deleted_at is null;
```

Edge rules (D-068):
- `src` ≠ `dst`. A link's `src`, `dst` and `type` never change; a different link is a new row. Only one live row per (`src`, `dst`, `type`).
- **Status lifecycle:** devices create `manual` links. Only the laptop writes `suggested` ones, always with a `reason`. A device keeps (`kept`) or dismisses (`dismissed`) a suggestion, and Undo puts it back to `suggested`. A `manual` link never becomes `suggested`.
- `reason`, `score` and `expires_at` belong to the laptop: sync ignores them from devices.
- **`mentions` edges come from `[[wikilinks]]` in a node's body** (D-072):
  - Both the laptop and the device derive them on save, the same way.
  - The id is a UUIDv5 of (src, dst) in a fixed namespace, and the edge is stamped with the save that caused it, so both copies are the same row.
  - A link resolves to the oldest live node with that title (case and spacing ignored; never itself, never a radar suggestion).
  - Removing the link tombstones the edge; adding it back restores the same row.
  - A mention is always `manual`, can't be made or deleted by hand, and a device may only write one with its deterministic id.
- **A dismissed pair is never suggested again:** the dismissed row stays live (it isn't tombstoned), and suggestion jobs skip any pair, in either direction, that has a live `dismissed` edge.
- **Suggested links** (P2-11, D-077) are made by the laptop's `link_suggest` job: `src` is the node it ran for, `dst` the neighbour; type `relates_to`, `extends` or `contradicts`; the id is a uuid5 of (src, dst, type); `expires_at` is 30 days on. An untouched suggestion past `expires_at` has **faded**: nothing writes it, it's just no longer shown (the local graph and the device's `isLiveSuggestion` skip it). Which prompt and model made it is in `link_suggestions`.
- **Research matches** (P2-13, D-079) need no table of their own. A radar paper's node id is a uuid5 of its arXiv id, else its DOI, else its Semantic Scholar id, so the same paper (from either source, for any idea) is one node; a paper already saved as your own capture isn't suggested. Its abstract is its one content chunk. Each match's verdict is a `link_suggestions` row (`radar_judge`), so a paper is judged against an idea once. A match is a `source` node with `status = 'suggested'` and `metadata.radar`, plus a `suggested` edge from the paper to the idea, carrying the reason. Keep makes the node `active` and the edge `kept`; Dismiss makes the edge `dismissed`. Suggested papers stay out of the main graph until kept. Only the radar makes a node `suggested`, with one exception: a device may set a radar paper (`metadata.radar`) back to `suggested`, the Undo of Keep in the feed (P2-16, D-082).

`nodes.metadata` by type (validated by Pydantic, not the DB):

All nodes: `processed` (bool). Thought and link captures made in Phase 1 are stored with `processed = false`; Phase 2 processes them (D-022). `unresolved_links`: the normalised titles of `[[links]]` in the body that don't match a page yet, so a page made later links up (D-072).

Node types (D-072): every type can be created. Journal entries are `private` unless said otherwise. A node can change type among note, idea, topic and person; other types keep theirs. `suggested` is the radar's: a device can keep a suggested paper (`active`) or archive it, and can put a radar paper back as a suggestion (Undo of Keep, D-082), but can't make anything else suggested. Journal entries are read like captures: chunked and embedded for search and chat, on the local model since they're private (P2-17, D-083). A new entry's title is the time of day and date it was started ("Evening, 14 Oct"). An imported entry (P2-18, D-084) is one file: its id is a uuid5 of the file name and the day, so importing again updates it instead of adding another; `created_at` is its date (noon when no time is known), its title "14 Mar 2024" or "Evening, 14 Mar 2024", and `metadata.imported` holds `file`, `dated_by` (`file_name`, `heading` or `modified`) and `time` (whether the time is known). Imports aren't linked to anything; an entry deleted in Spark stays deleted on re-import. Think with me (P2-19, D-085) writes into the entry's `body`: each session adds a section headed `## Thinking · 21:40`, then each answered question in italics (`*…*`) followed by the answer in plain text; skipped questions aren't written. The list's "Thought it through with Spark" is read from that heading. Distill (P2-20, D-086): a device asks with a `distill_requested` event (`node_id` = the entry, nothing else); the laptop answers with up to 5 **proposals**, `note` or `idea` nodes with `status = 'suggested'`, `private = false`, `metadata.processed = false` and `metadata.distill = {entry_id, event_id, prompt}`, each with a suggested `derived_from` edge to the entry and at most two suggested `relates_to` edges to existing items; and it writes `metadata.distill = {event_id, at, proposals}` on the entry (server-owned) to say the request is answered. Keep = the node `active` and its edges `kept` (then it's ingested); Drop = `archived` and `dismissed`; a device may put a kept or dropped proposal back to `suggested` (Undo). Proposals waiting to be kept are not ingested.

| type | metadata keys |
| --- | --- |
| source | `kind` (web/pdf/paper/video), `authors`, `published_at`, `arxiv_id`, `doi`, `s2_id`, `abstract`; from the radar (P2-13, D-079) also `year`, `site`, `pdf_url` and `radar` (`source`: arxiv / semantic_scholar, `found_at`, `ideas` and `queries` it was found for, `matched_at`); from ingestion (D-073) `site`, `year`, `fetched_title` and `ingest` (`status`: ok / no_text / metadata_only / waiting_pdf / waiting_file / needs_ocr / unreadable / too_big, `at`, and `pdf`: why a paper kept its abstract instead of its PDF). PDFs (P2-09, D-075): `save_pdf` (the only key a device sets: "Also save the PDF"), `pdf` (`pages`), and `reading` (`page`, `pages`) while a PDF is being summarised. A source with no `source_url` is a file (a PDF) |
| idea | `domain_tags` (e.g. ["propulsion","plasma"]); `research_form` (P2-12, D-078): `core_question`, `terms`, `subfields`, `queries`, `written_by` (`spark` / `you`), `at`, and for Spark's own `source_sha` (the idea text it was written from), `prompt` and `model`. A device may set it only as an edit (`written_by: "you"`), which makes it the person's; and `research_form_requested` (P2-14, D-080): "Regenerate" from a device, which makes Spark write a new form (even over the person's) and is dropped once it has |
| goal | `outcome`, `why`, `weeks` (the timeframe, 1–104), `weekly_minutes` (the hours for this goal, D-094), `plan_version`, `starts_on` (set by Start), `paused_at`, `finished_at` (a finished goal is also `archived`; never both), `assumed` (fields the conversation filled by default), `draft` and `clarify` (below), `give_times` ("Give these times in my week", P3-13; absent means on), `colour` (its colour on the calendar, `ochre`/`malachite`/`fig`/`lotus`, P3-14; absent or null means none). Validated by `schemas/goals.py` (P3-01, D-098a) |
| milestone | `goal_id`, `plan_version`, `period_start`, `period_end` (in order), `est_minutes` |
| target | `goal_id`, `milestone_id`, `plan_version`, `kind`, `est_minutes`. `action`: recurring (`rrule`, daily or weekly; `est_minutes` a week; `task_id` once started). `once`: a one-off (`due_date`, else the start day; `est_minutes` in all; `task_id` once started, or an existing task the plan reuses). `metric`: `metric_id`, `target` (as `metrics.target`) and `previous_target` (restored on pause or finish, D-098b). `full` (an action or metric target on a lighter week, D-107): its shape before the first lighter week, `est_minutes` with `rrule` or `target`, for "Back to the full plan"; null or absent otherwise, never on a one-off. A slot (P3-13, D-113; `action` or `once`): `start_time` ("HH:MM") with the `rrule` or `due_date`; before Start only when the person set it, and Start writes the ones it placed; `no_time` when the person cleared it. After Start the task's own time counts |
| journal_entry | `mode` (free/guided/chat), `prompt`, `chat_transcript_ref` |
| review | `period` (week/month), `period_start`, `stats_snapshot` |

**Goal plans** (P3-02, D-098a, D-100):
- A plan is the goal node plus its milestones and targets, each linked to the goal by a `part_of` edge (child → goal; id a uuid5 of the pair). Only the current `plan_version`'s live milestones and targets make up the plan; an adjust archives the targets it leaves out.
- **A device writes a plan node's metadata whole**, checked by `schemas/goals.py` (for every other type, a device's metadata beyond its few keys is ignored). The laptop's own keys (`processed`, `unresolved_links`) stay.
- **A goal being talked through** (P3-04, D-102) is a `goal` node with `draft: true`, written on the device. While it's a draft, `outcome`, `weeks` and `weekly_minutes` may be missing, it can't start, and the graph and link suggestions leave it out. `clarify` holds the conversation: `{turns: [{question, asks (outcome · timeframe · why · weekly_hours · week_total), replies (≤ 4), answer (null until answered, "" skipped)}] (≤ 6), done}`. When it's done the device fills the fields, sets `draft: false` and the title to the outcome, and keeps `clarify`.
- **A plan proposal** (P3-05, D-103) is the laptop's suggested `milestone` and `target` nodes for a whole goal that hasn't started. A new proposal or a trim archives the unstarted ones it replaces. The goal's `metadata.proposal` is server-owned: `{job_id, at, planned_minutes, trim, note, trimmed, over_budget}`, where `note` is what the person asked to change (P3-06, D-104) and `trimmed` means made lighter once automatically. A device's push never overwrites it.
- **States:** a proposal is `suggested` (the laptop's, P3-05); a plan written by hand is `active` with no `starts_on`; **started** means `starts_on` is set. Start makes every node `active`; paused is `paused_at`; finished is `archived` with `finished_at`.
- **Start** creates a task per action (id a uuid5 of the target, so starting twice is a no-op; a recurring task's `est_minutes` is the target's weekly minutes over its days a week, rounded half up) or links the task the plan reuses (`goal_id`, a day when it has none, and a time when it has none), and sets each metric target. Pause and finish archive the recurring tasks and put each metric's `previous_target` back; resume opens them again. One-off tasks stay the person's, except a plan-made one an adjust drops.
- The logic lives twice, in `services/goals.py` and `frontend/src/lib/goals.ts`, checked by the same cases (`frontend/src/lib/goals.cases.json`, written by `backend/scripts/goal_cases.py`).

## Link suggestions (server-only, P2-11)

```sql
link_suggestions (
  id uuid pk default gen_random_uuid(),
  node_id uuid not null references nodes,       -- the node the job ran for
  candidate_id uuid not null references nodes,  -- a neighbour it was judged against
  pair_type text not null,                      -- the two node types, sorted: 'idea-source'
  similarity real not null,                     -- best chunk cosine similarity
  related boolean not null,                     -- the judge's verdict
  edge_type text check (edge_type in ('relates_to','extends','contradicts')),
  strength text check (strength in ('strong','some','weak')),
  reason text,
  score real,                                   -- similarity × strength (× 1.25 idea↔source); null if not related
  edge_id uuid null references edges,           -- the suggestion it became, if any
  job_id uuid,
  prompt_name text not null, prompt_version text not null, model text not null,
  created_at timestamptz not null default now(),
  check (node_id <> candidate_id)
)
create unique index uq_link_suggestions_pair on link_suggestions
  (least(node_id, candidate_id), greatest(node_id, candidate_id));
```

- **Every judged pair** is a row, related or not, so a pair (either way round) is judged once. Pairs that have ever had an edge are never judged either.
- **The quality signal** (ARCHITECTURE §8) is SQL over these rows joined with their edges' *current* status: kept, dismissed, faded (untouched past `expires_at`), waiting, removed (unlinked), per `pair_type`, prompt version and model (`GET /api/links/stats`). Keeping or dismissing on a device arrives by sync and counts the same way; Undo just changes the status back. Nothing is counted on write.
- Migration `0007_link_suggestions`.

## Attachments (Phase 2)

```sql
attachments (
  id uuid pk,
  node_id uuid not null references nodes,
  filename text not null, mime_type text not null,
  size_bytes bigint not null check (size_bytes <= 52428800),   -- 50 MB limit (design decision)
  sha256 text not null,                     -- de-duplication and integrity
  storage_path text,                        -- on the laptop under DATA_DIR; null until uploaded
  -- syncable columns (metadata syncs; the file uploads separately after the row)
)
```

On the phone, an offline PDF capture keeps the file in IndexedDB (Dexie version 3, `files`) until it uploads. Files never live in Postgres: they're in `DATA_DIR/attachments/<sha256>.pdf`, one file per content (P2-09, D-075).

Rules (D-068):
- `sha256` is 64 lower-case hex characters; `size_bytes` is 0 to 50 MB (D-066). Both are checked by the database as well as by sync.
- `storage_path` belongs to the laptop: sync ignores it from devices, and it stays null until the file arrives (P2-09).
- An attachment's `node_id`, `sha256` and `size_bytes` never change; a different file is a new attachment. Renaming (`filename`) is an ordinary edit.
- The file uploads with `PUT /api/attachments/{id}/file` after the row has synced, and must match the row's `sha256` and size. Setting `storage_path` then queues the node's ingestion (P2-09).
- A PDF the laptop downloads itself (a PDF link, or an arXiv paper with `save_pdf`) gets an attachment with `origin_device = 'laptop'` and an id of uuid5(node id / sha256), so reading the link again never makes a second row.
- A tombstoned attachment keeps its file (no hard deletes).

## Extracts (server-only, P2-07)

```sql
extracts (
  node_id uuid pk references nodes on delete cascade,
  format text not null check (format in ('markdown','text','pdf')),   -- pdf: migration 0006
  text text not null,                      -- the page's readable text (an arXiv paper's abstract)
  source_url text,                         -- the address actually read, after redirects
  content_sha256 text not null,
  char_count int not null,
  fetched_at timestamptz not null default now()
)
```

- One row per link that had text to read. The chunker (P2-08) reads it for links, and a node's `body` for thoughts.
- A `pdf` extract (P2-09) holds every page's text, empty pages included, separated by form feeds, so page n is the n-th part; the chunker gets `(page, text)` and gives chunks `{"page": n}` or `{"pages": [a, b]}`. It's for PDF files and for links whose PDF was read. It's kept off the node so whole articles never sync to the phone (D-073).
- `metadata.processed` becomes true once ingestion has read a capture. Only an edit to `body`, `source_url` or `type` makes it false again; a new address also drops the old page's `site`, `authors`, `year` and the rest.

## Chunks and embeddings (server-only)

```sql
chunks (
  id uuid pk default gen_random_uuid(),
  node_id uuid not null references nodes on delete cascade,
  kind text not null check (kind in ('content','summary','research_form')),
  seq int not null,
  text text not null,
  locator jsonb,                           -- {"page": 4} or {"heading_path": ["Methods","Setup"]}
  token_count int,
  summary text,                            -- a content chunk's own summary (map step; P2-08)
  embedding vector(768),                   -- nomic-embed-text (D-067); null until embedded
  embedding_model text,                    -- null until embedded
  created_at timestamptz not null default now(),
  unique (node_id, kind, seq)
)
create index ix_chunks_embedding_hnsw on chunks using hnsw (embedding vector_cosine_ops);
create index ix_chunks_text_fts on chunks using gin (to_tsvector('english', text));
```

- `research_form` chunks hold the LLM's rewrite of an idea into research language; the research radar and idea↔paper linking match against these. There's one per idea (seq 0), always derived from `metadata.research_form` (P2-12): rebuilt, and embedded again, whenever the form changes, and removed if the node stops being an idea.
- Changing the embedding model means re-embedding everything; `embedding_model` makes a mixed state detectable. A model with a different dimension also needs a migration (`EMBED_DIM` in `app/models/ingest.py`).
- A chunk is written first and embedded later (P2-08), so `embedding` and `embedding_model` are null until then.
- **Content chunks** come from `chunk_node`, from the node's text (D-074): a link's `extracts.text` plus your note, or a body. New text replaces the node's content and summary chunks; research-form chunks stay.
- **`summary`** (column) holds each content chunk's own summary, written one by one by `summarise_node`, so a long document resumes where it stopped.
- **The `summary` chunk** (seq 0) is the summary of summaries, also kept in `nodes.metadata.summary`. Only documents of more than one chunk get one.
- `nodes.metadata.chunked` (`sha256`, `count`, `at`) records what was last chunked, so the same text isn't chunked again.
- Migration `0003` creates the `vector` extension; its downgrade drops it.

## Google Calendar (Phase 3, D-097)

```sql
calendar_events (                        -- pulled only: the laptop writes, devices read (P3-01)
  id uuid pk,                             -- uuid5 of (calendar_id, event_id, occurrence start)
  calendar_id text not null,              -- Google's calendar id
  event_id text not null,                 -- Google's event id (an instance id for a recurring occurrence)
  title text not null,
  all_day boolean not null,
  starts_at timestamptz null, ends_at timestamptz null,   -- timed events
  start_date date null, end_date date null,               -- all-day events; end_date exclusive, as Google gives it
  busy boolean not null default true,     -- Google's transparency: opaque = busy
  spark_task_id uuid null,                -- set when a Spark task wrote it (not a foreign key; the task may be gone)
  -- syncable columns
  check ((all_day and start_date, end_date set, times null) or (not all_day and times set, dates null)),
  check ((all_day and end_date > start_date) or (not all_day and ends_at >= starts_at))
)

calendar_sync (                          -- server-only: one row per Google calendar the laptop knows
  calendar_id text pk, name text not null,
  read boolean not null default false,    -- chosen in Settings to read
  is_spark boolean not null default false,-- the calendar named Spark that Spark writes to
  sync_token text null,                   -- Google's incremental-sync token
  last_synced_at timestamptz null, last_error text null
)

google_auth (                            -- server-only, one row (id = 1): the laptop's Google sign-in (P3-10, D-108)
  id int pk default 1 check (id = 1),
  account text null,                      -- the Google account's email (its primary calendar id)
  refresh_token text not null,
  access_token text null, access_expires_at timestamptz null,
  scope text not null,                    -- what Google granted (the calendar scope)
  state text not null default 'connected',-- connected | needs_reconnect (Google refused the refresh: expired or revoked)
  last_error text null,                   -- "Can't reach Google", while it lasts
  connected_at timestamptz not null
)
```

- Recurring Google events are read expanded (`singleEvents`), one row per occurrence, from 7 days back to 8 weeks ahead (D-098h). A cancelled occurrence becomes a tombstone.
- The OAuth tokens live in `google_auth`, not `settings` (D-108): the nightly `pg_dump` skips that table's data (`--exclude-table-data`), so no backup holds them, and a restored database asks for Connect again. Never synced, never exported.
- `calendar_sync` gets a row for every calendar the account sees when Settings looks (P3-10); `read` is the owner's choice, kept across looks. The calendar the account owns named "Spark" is `is_spark` (found, or made on Connect) and isn't a read choice. Disconnect deletes the rows.
- The device's store keeps `calendar_events` in its own Dexie table, filled by pull and never queued (`PULL_TABLES`, store version 4).
- **The read (P3-11, D-111):** the worker reads the calendars chosen to read every 10 minutes (and Settings' Sync calendar now): a full read of 7 days back to 8 weeks ahead in the laptop's zone, expanded, the first time, after a 410 and once a day; otherwise incremental by `sync_token`. An occurrence is found again by `(calendar_id, event_id)`; a new row's id is the uuid5 of (calendar, event, original start). Cancelled events or series, events moved out of the window, unseen ones after a full read, calendars switched off or gone, and Disconnect all tombstone (`deleted_at`). An unchanged event isn't written, so devices don't pull it again. A title Google doesn't give is "Busy"; `busy` is false for Google's "transparent" (free) events.
- **The Spark calendar (P3-12, D-112)** is read the same way, always. Events its tasks wrote aren't kept as rows (they show as the task, and don't count as busy time); anything else in it, a copy of a task's event included, is a row like any other event, with `spark_task_id` null.

## Companion memory

```sql
companion_facts (
  id uuid pk,
  text text not null,                       -- "Practises guitar more on weekends"
  category text,                            -- rhythm / helps / derails / preference
  source_node_id uuid null references nodes, -- usually the review it came from
  status text not null default 'proposed' check (status in ('proposed','confirmed','retired')),
  -- syncable columns
)
```

Only `confirmed` facts are injected into LLM context. (The design suggested letting unconfirmed facts influence suggestions lightly; that is open in `DESIGN_REVIEW.md` C4. Until decided, confirmed-only holds.)

## Jobs, radar, sync (server-only)

```sql
jobs (
  id uuid pk default gen_random_uuid(),
  kind text not null,          -- ingest_node, chunk_node, summarise_node, embed_node, llm_check, research_form,
                               -- link_suggest, map_quick_log, distill_journal, propose_trackers, plan_goal,
                               -- radar_fetch, radar_match, review_narrate
  priority int not null default 100,        -- lower = sooner: 10 interactive, 50 post-sync, 100 background
  status text not null default 'queued' check (status in ('queued','running','done','failed','parked')),
  input jsonb not null default '{}', output jsonb,
  attempts int not null default 0, error text,
  prompt_name text, prompt_version text, model text,
  dedupe_key text,                           -- the same work can't be queued twice (D-063)
  run_after timestamptz not null default now(),   -- backoff: not claimed before this
  lease_until timestamptz,                   -- a running job past its lease goes back to queued
  created_at timestamptz not null default now(), started_at timestamptz, finished_at timestamptz
)
create unique index uq_jobs_dedupe_key_open on jobs (dedupe_key) where status in ('queued','running');
create index ix_jobs_claim on jobs (priority, created_at) where status = 'queued';
-- status: done; parked = needs a look (validation twice, network 4 times, "needs OCR", or the
-- worker died mid-job 4 times); failed = a bug (no retry). D-069.

radar_queries (
  id uuid pk default gen_random_uuid(),
  idea_node_id uuid not null references nodes,
  query text not null,                       -- derived from the idea's research form
  sources text[] not null default '{arxiv,semantic_scholar}',
  last_run_at timestamptz, active boolean not null default true,
  created_at timestamptz not null default now()
)

sync_conflicts (
  id bigserial pk, table_name text, row_id uuid,
  kept jsonb, discarded jsonb, resolved_by text default 'lww',
  created_at timestamptz not null default now()
)

-- radar_queries (P2-12, D-078) mirror the idea's research form: one active row per query in
-- the form. A query that leaves the form is deactivated, not deleted (it keeps last_run_at);
-- a new one is added. They're rebuilt when Spark writes a form and when an edited form
-- arrives by sync. Private ideas' queries are active too (the owner's choice).

-- settings["radar"] (P2-13): queued_at (the nightly schedule's memory), last_run_at, trigger,
-- queries, papers_found, papers_new, semantic_scholar (ok / rate_limited), arxiv_failed.

settings (key text pk, value jsonb not null)   -- display_name ("Shash"), embedding model, feature flags (EXPORT_DIR lives in .env; D-056)
```

`settings` is server-only: the phone reads `display_name` but edits it only while the laptop is reachable. Per-device preferences (theme, "Always dark in Journal" from P2-17) are stored on the device, not here (D-030). `goal_week_minutes` (P3-03, D-101) is the hours a week for all goals, in minutes (an integer; absent until asked), cached on the device and edited in Settings while the laptop is reachable. `goal_free_window` (P3-11, D-098d, D-111) is when goals can have time: `{weekdays: {start, end} | null, weekends: {start, end} | null}` with "HH:MM" times in the laptop's zone (absent until set; clearing it deletes the key). With it set, the week's hours for all goals are the window minus calendar busy time inside it, and the typed `goal_week_minutes` stops counting; cached on the device like it. `goal_gap_minutes` (P3-13, D-113) is the minutes kept free around a goal's slot (0–120; absent means 15), cached on the device too. `calendar_send_tasks` (P3-12, D-112) is whether timed tasks go to Google (a boolean; absent means yes), changed in Settings → Calendar. `calendar_colours` (P3-14, D-114) is each read calendar's chosen colour, `{calendar id: colour}`, sent one at a time (null clears it) and cached on the device; the calendar screen refreshes that cache when the laptop is reachable. `companion_note` (P2-23, D-089) holds the day's companion note: `{day, text, facts (a fingerprint of the facts it was written from), at, prompt, model}`; one at a time, rewritten when the facts change and it's 2+ hours old.
