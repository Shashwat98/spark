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

Open design questions (memory confidence, companion note in Phase 1, recurring tasks in "Still open", and others) are tracked in `DESIGN_REVIEW.md` until answered; record the answers here as new entries.
