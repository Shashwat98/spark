# Roadmap

Five phases, each ending in a **usage gate**. Don't start the next phase until the gate passes: if I'm not using what exists, more features won't fix that. No dates; phases move at whatever pace life allows.

Order rationale: tracking comes first because an untracked day is gone for good, while notes and journal entries can be imported later. The second brain comes next because connecting ideas to research is the main reason the brain exists.

Detailed tickets live in `PHASE_<N>_PLAN.md`, written at the start of each phase. `PHASE_1_PLAN.md` is done; `PHASE_2_PLAN.md` is done (built while the Phase 1 gate ran, D-060); both gates passed (D-092). `PHASE_3_PLAN.md` is current. Status is in `PROGRESS_PHASE_3.md` (Phase 3), `PROGRESS_PHASE_2.md` (Phase 2) and `PROGRESS.md` (Phases 0–1).

---

## Phase 0 — Repo and local environment

- [x] GitHub repo created (private), this scaffold committed
- [ ] Docker, Ollama, Tailscale, uv, Node + pnpm installed on the laptop
- [x] `docker compose up -d db` runs Postgres with pgvector
- [x] Ollama serves at least one instruction model and one embedding model (D-067)
- [ ] Tailscale installed on laptop and phone; `tailscale serve` works

**Gate:** the phone can open `https://<laptop>.<tailnet>.ts.net` while on mobile data.

---

## Phase 1 — Core, tracker and design foundation (no LLM required)

- [ ] Backend skeleton, migrations, single-user auth
- [ ] Areas → trackers → metrics, with versioning and archive rules
- [ ] Events (metric logs, quick logs stored raw), tasks (one-off + recurring, "Still open"), unprocessed thought/link captures
- [ ] Sync: client UUIDs, outbox, push/pull, tombstones, LWW, conflict log
- [ ] Design foundation: tokens, self-hosted fonts, papyrus texture, app shell, primitives, connection states
- [ ] Sisyphus treadmill loader with verified quotes
- [ ] Screens: login, settings (minimal), tracker builder + Track overview, Today, quick capture (thought, link, quick log, task), metric history
- [ ] Nightly export (markdown + CSV) and `pg_dump`
- [ ] Screenshot pass and accessibility audit

**Gate:** I've logged on 14 of 14 days, at least some of it offline on the phone, and synced without losing anything.

---

## Phase 2 — Second brain, journal and research radar

- [ ] LLM layer: client, router (private guard), prompt files, structured output, worker with priorities, `/llm/status`
- [ ] Nodes and edges; markdown editor with `[[wikilinks]]`
- [ ] Ingestion: URL, PDF, journal import; structure-aware chunking; map-reduce summaries; embeddings
- [ ] Android share target
- [ ] Hybrid search; "chat with my notes" with chunk citations
- [ ] Suggested links (dashed edges, keep/dismiss, 30-day fade) and keep/dismiss stats
- [ ] Research form for ideas; research radar (arXiv + Semantic Scholar) and "Research matches" feed
- [ ] Local graph view (Sigma.js), filters, topic clusters
- [ ] Journal: free write, guided prompts, "think with me" chat, distill-to-notes
- [ ] Quick-log mapping to metrics (proposed → one-tap confirm)
- [ ] LLM-proposed tracker structure from a sentence
- [ ] Model selection evals recorded in `docs/evals/`

**Gate:** 50+ notes in the brain (including imported journal entries), at least one research match I actually found useful, and I keep more suggested links than I dismiss.

---

## Phase 3 — Goal guide

- [ ] Clarify chat (outcome, timeframe, reason, weekly time)
- [ ] Schema-validated plan: milestones → weekly targets → actions / metric targets
- [ ] Fit check against available time across all goals; lighter plan if it doesn't fit
- [ ] Commit: goal nodes + tasks / metric targets on trackers
- [ ] Weekly planned-vs-done and "adjust, don't scold" suggestions (from the goal page; D-093)
- [ ] Google Calendar, both ways: events on Today and in the fit check; timed tasks to a Spark calendar (D-097)
- [ ] A plan's actions placed at real times in the free window, and a calendar grid (week on the laptop, day on the phone) showing them among the calendar's events (D-109)

**Gate:** one real goal has run for 4 weeks on a generated plan, and I adjusted it at least once instead of abandoning it. The calendar has synced both ways for those 4 weeks with nothing duplicated or lost.

---

## Phase 4 — Reviews and companion

- [ ] Guided weekly review (areas, goals, trends, new notes, research matches, three prompts)
- [ ] Monthly trajectory report: SQL patterns + LLM narrative + two reflective questions
- [ ] Companion memory: proposed facts from reviews, confirm/edit/retire, injected into conversations
- [ ] Self-hosted SearXNG; search-first answers with citations for world-knowledge questions
- [ ] Gamification tuning (per-area on/off, welcome-back moments)
- [ ] Capacitor wrap only if PWA limits actually bite (storage eviction, widgets, quick-capture tile)

**Gate:** I've done 4 weekly reviews and 1 monthly review, and the monthly report told me something I didn't already know.

---

## Designed screens by phase

The design's priority tiers say what was designed first; this table says when each screen is built (D-020). Specs are in `SCREENS.md`.

| Screen | Design priority | Built in |
| --- | --- | --- |
| Loading (treadmill) | 1 | Phase 1 |
| Today | 1 | Phase 1 (companion note from canned lines, D-034) |
| Quick capture sheet | 1 | Phase 1 (thought, link, quick log, task); PDF in Phase 2 |
| Tracker builder | 2 | Phase 1 (by hand); "Spark's sketch" in Phase 2 |
| Metric history | 2 | Phase 1 |
| Settings and status | 3 | Phase 1 (minimal); full in Phase 4 |
| Brain graph (mobile + desktop) | 1 | Phase 2 |
| Research matches feed | 2 | Phase 2 |
| Note / idea page | 2 | Phase 2 |
| Journal (+ Think with me, Distill) | 2 | Phase 2 |
| Goal guide | 3 | Phase 3 |
| Weekly review | 3 | Phase 4 |
| Monthly trajectory report | 3 | Phase 4 |
| Companion memory | 3 | Phase 4 |

**Not designed yet:** login, Track overview, phone/laptop setup and onboarding (Phase 1: composed from the design system, then reviewed), goals list (needed by Phase 3), desktop layouts for all screens except the Brain graph (follow `DESIGN.md` §8).

---

## Later (not planned)

iOS, API routing for heavier tasks, voice capture, OCR for scanned PDFs, per-field sync merge.
