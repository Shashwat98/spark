# Design Brief: Spark

Paste this whole document into Claude Design. Start with the three priority screens, then expand.

---

## The product in one paragraph

Spark is my personal AI companion for self-improvement. It has five parts on one shared core: a **second brain** (a knowledge graph that connects my own ideas, mostly about space, physics and technology, to active research papers), a **tracker** where I define my own life areas and KPIs, a **journal** where I can think out loud with the AI, a **goal guide** that turns a goal into a realistic weekly plan, and **reviews** that show my patterns and trajectory over weeks and months. It's a single-user app: I am the only user.

## How it should feel

- **A companion, not a coach with a clipboard.** Calm, warm, encouraging, curious. It accepts where I am and helps however it can.
- **No guilt.** Never red "failed" states for missed days, never streaks that reset to zero, never nagging copy. Consistency is shown as "4 days this week" and "best run: 12 days". Coming back after a gap gets a welcome.
- **Quiet by default, rich on demand.** Logging must feel instant and light. Depth (graphs, patterns, research) is there when I go looking.
- **Curious about the universe.** The things I care most about are space, physics and technology. A subtle sense of that (depth, night sky, orbits, constellations-as-graph) could inform the visual language, but it must stay calm and legible, not sci-fi chrome. Treat this as one direction to explore, not a requirement.
- **Not gamey-loud.** Gamification exists (XP and a level per area) but is understated and can be switched off per area.

## Not another generic AI app

Spark must not look like the current wave of AI-generated product UIs. Avoid these defaults explicitly:

- purple-to-blue gradients, glowing orbs, glassmorphism panels
- Inter (or any single neutral sans) for everything
- uniform rounded cards in a grid; a centred hero with three feature cards
- sparkle/magic-wand icons to mean "AI"; emoji as icons
- dashboards of identical stat tiles
- soft grey-on-white with no point of view

Push toward a point of view instead:

- **A typographic voice.** A characterful display face (an editorial serif or a distinctive grotesk) paired with a highly readable text face. Type carries the identity more than colour does.
- **Editorial layout.** Asymmetry, generous whitespace, strong hierarchy, content that reads like a well-set notebook or journal, not a SaaS admin panel.
- **One illustration language: minimal outline drawing.** The Sisyphus loading animation (below) sets the style: thin, even-weight single strokes, no fills, no shading. Reuse that line style for empty states, onboarding and the graph's visual vocabulary, so the whole app feels drawn by one hand.
- **Restraint in colour.** A mostly neutral, warm palette with one or two accents used with intent (for example, a single accent for "suggested by the companion").
- **Motion that means something.** Slow, calm, physical; no bouncy micro-animations everywhere. Respect reduced-motion settings.

## Loading screen: Sisyphus

The first thing I see. A very minimal, outline-style animation of Sisyphus pushing his rock up a slope, with a short quote underneath.

- **Drawing:** thin single-weight strokes on a plain background (light and dark). The figure, the rock and the slope line only. No face detail, no fills, no ground texture.
- **The loop:** he pushes the rock up the slope, pauses at the top, then walks back down unhurried. Show the walk down as calm, not as the rock rolling away in failure. (Camus found the meaning of the myth in that walk back down; it fits a companion that accepts where I am.)
- **Quote:** one short quote per launch, chosen from a rotating set: Aristotle, Nietzsche, Kafka, Epictetus, the Buddha, Marcus Aurelius, Seneca and others. Show the quote text, the person, and the work in a quiet line (for example "Epictetus · Enchiridion 5").
- **Typography:** the quote set in the display face, generous size, left-aligned or centred: your call, but it should feel like a page from a book.
- **Behaviour:** it appears only when loading actually takes a moment (cold start, sync after a long offline period, waiting on a slow AI response), not as an artificial delay. Tap anywhere to continue. A static version (final pose, no motion) for reduced-motion settings.
- **Deliverable for this screen:** the key poses of the figure as clean outline SVG (at least: push start, mid-push, top, walking down), so it can be animated in code.

## Platforms and constraints

- **Mobile-first PWA on Android** (design at 360–412 px wide) plus a **desktop web** layout (laptop, ~1280–1440 px).
- **Light and dark themes**, both first-class. Dark will be used at night for journaling.
- One-handed use on the phone: primary actions within thumb reach; quick capture reachable from every screen.
- Accessible contrast (WCAG AA), tap targets ≥ 44 px, works with system font scaling.
- **Two connection states the UI must always handle gracefully:**
  1. **Laptop offline:** everything for capture still works; the AI features are unavailable. Show a quiet status ("Laptop offline · capture still works · 3 waiting to sync"), and grey out AI actions with a short explanation, never an error.
  2. **AI is working:** most AI work is slow and runs in the background (seconds to minutes). Show it as calm, non-blocking progress ("Finding connections…"), never a spinner that blocks the screen.

## Design system request

Before screens, propose a small design system: colour tokens (light + dark), type scale, spacing scale, radii, elevation, iconography style, and core components (buttons, inputs, chips, cards, list rows, bottom sheet, tab bar, toast, status pill, empty state, suggestion card). Give me **2–3 distinct visual directions** first so I can pick one.

---

## Screens

### Priority 1 (design these first)

**0. Loading screen** — Sisyphus outline animation + quote, as specified above. This screen sets the illustration and type language for everything else, so design it first.

**1. Today (mobile)** — the home screen.
- Greeting with today's date; a gentle one-line note from the companion (e.g. "You've practised guitar 3 days this week. Nice rhythm.").
- Today's tasks with one-tap completion.
- Compact logging cards for my daily trackers (generated from what I defined): e.g. Sleep (hours, quality 1–5), Guitar (minutes), Food (choice: home-cooked / outside / skipped), Check-in (energy 1–5, mood 1–5, one line).
- A persistent quick-log field ("What happened?") for free text.
- Connection/sync status pill.
- Bottom tab bar: Today · Track · Brain · Journal · More (Goals, Review, Settings).

**2. Quick capture sheet (mobile)** — opens from anywhere (floating button or tab-bar action) and from Android "Share → Spark".
- Capture types: thought / idea, link, PDF, quick log, task.
- When shared from another app (e.g. a YouTube link or an arXiv paper), pre-filled with the shared content.
- Optional tagging to an area or idea. Saves instantly, even offline.

**3. Brain graph with suggested links (desktop + mobile)**
- Local graph around a selected node (1–2 hops). Node types distinguished by shape/colour: idea, note, paper/source, topic, goal, journal entry.
- **Suggested links shown dashed**, with the AI's one-line reason on hover/tap, and Keep / Dismiss actions.
- Filters: type, area, time range. Toggle to the global view.
- Side panel (desktop) / bottom sheet (mobile) with the selected node's content and its links.

### Priority 2

**4. Research matches feed** — new papers the system found that relate to my ideas. Each card: paper title, authors, date, source (arXiv / Semantic Scholar), the idea it matched, the AI's reason, Keep (adds to graph) / Dismiss / Open.

**5. Note / idea page** — markdown body with `[[wikilinks]]`; for ideas, a collapsible "research form" (core question, technical terms, subfields) the AI wrote; linked notes, papers and journal entries; suggested links section.

**6. Tracker builder** — create areas → trackers → metrics. Metric types: yes/no, number + unit, 1–5 scale, duration, choice, free text; optional target and cadence. Also an "Describe what you want to track" field where the AI proposes a structure I can edit. First-run empty state that feels inviting, not blank.

**7. Metric history** — 30/90-day view per metric (line, dot strip for yes/no, counts for choices), "days this week", "best run", area level and XP (understated).

**8. Journal** — entry list; editor (distraction-free, beautiful in dark mode); "Think with me" chat mode where the companion asks questions; "Distill to brain" showing 0–5 proposed notes as suggestion cards I can keep, edit or drop.

### Priority 3

**9. Goal guide** — a conversational flow that ends in a plan: outcome → monthly milestones → weekly targets → actions, with a "fits your week" indicator (planned vs available time). Editable before committing. Weekly adjust view: planned vs done, framed kindly, with an offer of a lighter plan.

**10. Weekly review** — a guided ~15-minute flow: how each area went, trends, new notes and research matches, then three reflection prompts (what helped, what got in the way, anything to change).

**11. Monthly trajectory report** — a narrative written by the companion, each observation linked to its chart; two reflective questions at the end.

**12. Companion memory** — a list of things the companion has learned about me ("Practises more on weekends", "Late nights usually mean a low-energy next day"), each with Confirm / Edit / Retire.

**13. Settings and status** — sync status, pending items, AI status (laptop reachable? queue length), export, per-area gamification toggles.

---

## Realistic sample content

Use this instead of lorem ipsum.

- **Areas:** Health, Music, Career, Learning
- **Trackers:** Sleep (hours, quality 1–5) · Guitar practice (minutes, felt 1–5) · Food (choice) · Job applications (count) · Reading (pages) · Check-in (energy 1–5, mood 1–5, one line)
- **Ideas:**
  - "Could a magnetic sail use the solar wind for station-keeping at L1?"
  - "Graph neural networks for predicting orbital debris conjunctions"
  - "Is there an analogue of attention in how plasma waves couple?"
- **Matched papers (illustrative titles):**
  - "Magnetic sail thrust characteristics in variable solar wind conditions" — arXiv, 2026 — matched to the magnetic sail idea: "studies the same thrust mechanism under changing solar wind density"
  - "Learning conjunction risk from TLE histories with graph models" — arXiv, 2026 — matched to the debris idea
- **Journal snippet:** "Spent the evening reading about plasma propulsion again. I keep coming back to the idea that…"
- **Companion note on Today:** "Welcome back. No catching up needed: let's just log today."
- **Tasks:** "Draft cover letter for ML role" · "Practice scales 20 min" (recurring Mon/Wed/Fri) · "Read the magnetic sail paper"
- **Loading-screen quotes (public-domain translations):**
  - "Men are disturbed not by the things which happen, but by the opinions about the things." · Epictetus, *Enchiridion* 5 (tr. George Long)
  - "We become just by doing just acts, temperate by doing temperate acts, brave by doing brave acts." · Aristotle, *Nicomachean Ethics* II.1 (tr. W. D. Ross)
  - "All that we are is the result of what we have thought." · The Buddha, *Dhammapada* 1 (tr. F. Max Müller)

## Avoid

- Red/negative colour for missed days or unfinished tasks
- Dense dashboards as the home screen
- Confetti-heavy or arcade-style gamification
- Chat as the only interface; most interactions are direct and tap-based
- Global hairball graphs as the default graph view
- Blocking spinners for AI work

## What I want back

1. 2–3 visual directions that each take a clear point of view (mood, type pairing, colour, line-art treatment), each shown on the loading screen and the Today screen.
2. The chosen direction as a design system (tokens + core components), exportable as CSS variables or a Tailwind theme.
3. The same system written as a **DESIGN.md** with these sections: visual theme and atmosphere · colour palette and roles · typography rules · component styling · layout principles · depth and elevation · do's and don'ts · responsive behaviour · guidance for coding agents. This file goes into the repo and is what the code is built against.
4. The Sisyphus key poses as outline SVGs.
5. Priority 1 screens on mobile (and desktop for the graph), including the offline and AI-working states; then priority 2 and 3.
