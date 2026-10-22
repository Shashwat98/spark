# Spark — Product Spec

Spark is a personal, local-first AI companion that helps one person (me) improve across the parts of life I choose to track. It combines five functions on one shared data core: a second brain, a user-defined tracker, a journal, a goal guide, and a review layer.

The living design doc (with diagrams) is in claude.ai; this file is the condensed version that the codebase is built against. When they disagree, update this file and note the change in `DECISIONS.md`.

---

## Why it exists

1. Collect and organise my ideas, especially brainstorms about **space, physics and technology**, and connect them to **active research** in those fields.
2. Track anything I decide matters (diet, work, music, hobbies) without the app imposing a structure.
3. After weeks and months, see the patterns and the trajectory.

## Principles

- **A companion, not a coach with a clipboard.** Warm, adaptive, never punitive. No guilt copy, no streaks reset to zero, no decimal-point scorekeeping. Supportive is not the same as agreeable: it still names patterns honestly and kindly.
- **Capture is sacred, intelligence is async.** Logging takes under 10 seconds, works offline on the phone, and never waits on the LLM or the network.
- **You define what's tracked.** The app ships with no life areas, trackers or KPIs. It fixes only the value types.
- **The LLM suggests, you stay in control.** Suggestions are visibly marked; one tap keeps or dismisses them; ignored ones fade. Nothing requires a review session.
- **Numbers are computed, the LLM narrates.** Patterns come from queries over logs and are described in plain language, with the data one tap away.
- **Everything local.** The LLM runs on Ollama on my laptop. Slow is acceptable. Any single task can move to an API later by config.
- **Portable data.** Nightly export to markdown + CSV.

---

## Modules

### 1. Second brain

**Primary job: connect my ideas to active research.** Missing small everyday links is acceptable.

- **Capture:** text, URL (also via the Android share sheet), PDF, imported journal files, or an excerpt promoted from the journal or a chat. Works offline; processing waits for the laptop.
- **Chunking:** structure-aware (headings → paragraphs → sentences, never mid-sentence), ~400–800 tokens, 10–15% overlap. Each chunk keeps its parent, position, and page number or heading path for citations. Short items stay whole.
- **Summaries of long items:** map-reduce (summarise each chunk, then the summaries) so every call fits a small local model.
- **Research form of ideas:** for each idea note, the LLM writes a "research form" (core claim, technical terms, likely subfields). This is embedded and used for matching, because casual brainstorm language and paper abstracts don't embed close together.
- **Research radar:** on a schedule, query arXiv and Semantic Scholar with terms derived from idea notes; embed new abstracts; suggest "new paper relates to your idea X because…".
- **Linking:** nearest-neighbour search plus a one-line LLM reason. Suggested links appear as dashed edges in the graph; tap to keep or dismiss; ignored ones fade after 30 days.
- **Retrieval:** hybrid search (full-text + vector over chunks); "chat with my notes" cites the chunks used.
- **Graph view:** local graph (selected node + 1–2 hops) by default; filter by type, area, date; colour by type; topic clusters via community detection. Global view available but secondary.

### 2. Tracker (user-defined)

- **Structure:** Area → Tracker → Metrics, all created by me, or proposed by the LLM from a sentence ("I want to track guitar practice and how I feel after") and then edited.
- **Metric types:** yes/no, number + unit, 1–5 scale, duration, choice from my list, free text. Optional target and cadence (daily / weekly / chosen days / whenever).
- **Logging:** a generated one-tap form per tracker; a free-text quick log saved instantly and mapped onto metrics later by the LLM, shown for one-tap confirmation.
- **Noticing gaps:** if something recurs in quick logs or the journal with no metric, the companion suggests adding one. Never automatic.
- **History is permanent:** metrics are never hard-deleted or retyped in place. Rename keeps history; archive hides; changing type creates a new version.
- **Gamification (optional per area):** XP and a level per area. Consistency shown as "days this week" and "best run", never a reset. Returning after a gap is welcomed.
- **Starter check-in:** a suggested default tracker (energy, mood, one line). Editable and deletable.
- **Tasks:** one-off and recurring tasks, optionally linked to an area or goal.

### 3. Journal

- Free write, guided prompts (morning intent, evening reflection), and "think with me" chat where the companion asks questions.
- Import existing entries from text/markdown files; dates from filenames or headings.
- **Distill to brain:** proposes 0–5 atomic notes (ideas, decisions, open questions) linked back to the entry, as suggestions. Whole transcripts never enter the graph.
- Entries are private by default: if an API is ever added, private content never leaves my machines.

### 4. Goal guide

1. **Clarify** by chat: outcome, rough timeframe, reason, realistic weekly time.
2. **Decompose** into a schema-validated plan: outcome → monthly milestones → weekly targets → recurring actions or metric targets, each with a time estimate.
3. **Fit check:** planned time vs available time (including other goals). Doesn't fit → back to the LLM for a lighter plan before I see it.
4. **Commit:** goal, milestones and targets become nodes; actions become tasks or targets on my trackers.
5. **Adjust, don't scold:** weekly planned-vs-done; when plans keep not fitting, ask what got in the way and offer a lighter version.

### 5. Review layer

- **Daily:** check-in + today's tasks.
- **Weekly (~15 min, guided):** how each area and goal went, trends, new notes, new research matches; three prompts (what helped, what got in the way, anything to change).
- **Monthly trajectory report:** computed patterns (time per area, trends, relationships over ≥30 days) narrated in plain language with two reflective questions; every observation links to its data.
- **Companion memory:** an editable page of what the companion has learned about me (rhythms, what helps, what derails), built from reviews and confirmed by me. Read before every conversation; this is how it adapts.
- Reviews are saved as nodes so the trajectory can be read as a sequence.

---

## Platforms and connectivity

- **Laptop** = server: FastAPI app, Postgres, Ollama. The web app is available whenever the laptop is on.
- **Phone** = offline-first installable PWA (Android). When the laptop is unreachable: outbox for new entries, read cache, LLM features greyed out with a pending count. Syncs on reconnect, then queues LLM work for what arrived.
- **Network:** Tailscale between phone and laptop; nothing exposed publicly.
- iOS later (PWA or Capacitor wrap).

## Out of scope for now

Multi-user, cloud hosting, calorie/macro databases, integrations with other apps, voice capture.
