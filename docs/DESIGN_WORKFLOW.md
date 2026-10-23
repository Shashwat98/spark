# Design Workflow

How Spark goes from design exploration to built, checked UI. The point is to end up with a UI that has a clear point of view, not the generic look of most AI-built apps.

## The pipeline

| Stage | Tool | Output |
| --- | --- | --- |
| 1. Explore | Claude Design + `docs/DESIGN_BRIEF.md` | 2–3 visual directions → one chosen |
| 2. Codify | Claude Design → **`DESIGN.md`** in the repo root | Our own design system in the awesome-design-md section format |
| 3. Build | Claude Code + one taste skill | Components and screens built against `DESIGN.md` |
| 4. Look | `playwright-cli` | Screenshots at phone and laptop sizes, light and dark, every state |
| 5. Audit | Vercel `web-design-guidelines` skill | Accessibility, UX and performance issues to fix |

**Precedence when instructions conflict:** `SCREENS.md` and `design-system.md` > `DESIGN.md` > Claude Design mockups > the taste skill > the agent's defaults. The taste skill sharpens execution; it does not get to change our type, colour or illustration language.

**Status (2026-10-20):** stages 1 and 2 are done. Direction D · Small Planet was chosen; `DESIGN.md`, `design-system.md`, `SCREENS.md` and the loader files in `frontend/src/assets/sisyphus/` are in the repo. Open design questions are in `docs/DESIGN_REVIEW.md`.

---

## Stage 2 — Our own DESIGN.md, not a borrowed one

[awesome-design-md](https://github.com/VoltAgent/awesome-design-md) collects DESIGN.md files extracted from brands like Linear, Vercel, Notion, Stripe and Apple. **Don't drop one of those into this repo.** Those systems are exactly what the generic AI look imitates; using one guarantees a look-alike.

Use the collection for two things only:
- **The format.** Our `DESIGN.md` uses the same nine sections: visual theme and atmosphere · colour palette and roles · typography rules · component styling · layout principles · depth and elevation · do's and don'ts · responsive behaviour · agent prompt guide.
- **Calibration.** Read two or three (an editorial one, a calm product one) to see how specific a good DESIGN.md is (exact values, explicit don'ts), then write ours at the same level of precision.

Claude Design is asked (in the brief) to produce `DESIGN.md` directly. Commit it to the repo root; `CLAUDE.md` tells Claude Code to read it before any UI work.

## Stage 3 — One taste skill

> **Not used (D-047):** `minimalist-ui` no longer exists in taste-skill, and the specs are precise enough without one.

[taste-skill](https://github.com/Leonxlnx/taste-skill) is a set of agent skills that push coding agents toward more distinctive frontend work. Install **one** of them. Several at once give the agent conflicting instructions.

Recommended: **`minimalist-ui`** (editorial, restrained product UI), which matches the brief. The alternative is `high-end-visual-design`, but its spring motion conflicts with the brief's slow, calm motion. The default `design-taste-frontend` (v2) is marked experimental; if you try it, set its dials low for density and motion.

```bash
# from the repo root
npx skills add https://github.com/Leonxlnx/taste-skill --skill "minimalist-ui"
```

Skip the image-generation skills (`imagegen-*`, `image-to-code`): Claude Design already covers exploration, and Claude Code doesn't generate images.

## Stage 4 — Look at every screen

[playwright-cli](https://github.com/microsoft/playwright-cli) lets Claude Code open the running app, take screenshots and inspect the page. It's built for coding agents.

```bash
npm install -g @playwright/cli@latest
playwright-cli install --skills
```

Rules for Claude Code:
- After building or changing a screen, screenshot it at **360×800** (phone) and **1280×800** (laptop), in **light and dark**.
- Compare against the Claude Design frames and `DESIGN.md`; fix differences before calling the ticket done.
- Every screen has a dev-only state switch (`?state=empty|offline|ai-working|ai-paused|error`; `ai-paused` from P2-05, D-071) so each state can be screenshotted without staging real conditions.
- Screenshots go in `artifacts/screens/` (gitignored), not in the repo.

## Stage 5 — Audit

Vercel's [`web-design-guidelines`](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) skill is a reviewer, not a generator: 100+ rules across accessibility, UX and UI performance. Run it once a feature's screens exist, not while designing.

```bash
npx add-skill vercel-labs/agent-skills --skill web-design-guidelines
# then in Claude Code: "Audit src/features/<feature> against web-design-guidelines and propose fixes."
```

Review the proposed fixes before applying them; some will be stylistic and may conflict with `DESIGN.md` (which wins).

Install commands for skills change often; if one fails, check the repo's README.

---

## The Sisyphus loading screen

**When it shows**
- **Every cold start** (D-058, superseding the cold-start part of D-035): at once, for 8 s (D-059), unless switched off in Settings. `index.html` paints frame 1 before the app loads, so Android's splash (the app icon on the manifest's `background_color`, which can't be animated) hands straight over to him.
- **Other waits** (long sync, a slow AI answer, and cold starts with the switch off): only if they pass ~400 ms, then at least ~2.5 s so the quote can be read; tap anywhere to skip.
- `background_color` is the loading screen's paper, so the handoff from the splash is seamless.

**Animation** (superseded by the design handoff; `frontend/src/assets/sisyphus/README.md` is authoritative)
- It's a **treadmill**: Sisyphus stays fixed mid-slope, walking and pushing, while the small planet and its shrubs turn right to left beneath him. He never arrives (D-017).
- Four key frames (`sisyphus-frame-1-contact.svg` … `-4-recover.svg`) and two build layers (figure, planet) live in `frontend/src/assets/sisyphus/`.
- Legs are interpolated between key frames in JS with `requestAnimationFrame`, not CSS path animation (unreliable in Safari). The planted foot moves at exactly ground speed so there's no foot-skate.
- The boulder has a paper fill so shrubs passing behind it are hidden; everything else is stroke only.
- `prefers-reduced-motion`: a static frame, no animation.
- The SVG is inline and tiny, so it works offline with no extra request.
- The only time he reaches the top: finishing a goal shows a still drawing of the boulder on the summit.

**Quotes** — `frontend/src/content/quotes.json`

```json
{
  "id": "epictetus-enchiridion-5",
  "text": "Men are disturbed not by the things which happen, but by the opinions about the things.",
  "author": "Epictetus",
  "work": "Enchiridion",
  "locator": "5",
  "translator": "George Long",
  "edition": "Project Gutenberg text of Long's translation",
  "verified": true
}
```

Rules:
1. **Traceable only.** Every quote names a specific work and passage, and its text is checked against a full text of that work. "Quote sites" are not sources: popular quotes are frequently misattributed.
2. **Public-domain translations only.** In the US, translations published before 1929 are public domain; Project Gutenberg has most of them (Long's Epictetus, Ross's Aristotle, Müller's *Dhammapada*, Common's and Ludovici's Nietzsche, Long's Marcus Aurelius). Modern translations (for example Kaufmann's Nietzsche, most English Kafka) are still under copyright.
3. **Kafka:** the German originals are public domain; use your own translation and set `"translator": "own"`.
4. **Known misattributions to keep out:**
   - "We are what we repeatedly do. Excellence, then, is not an act but a habit." This is Will Durant (1926) summarising Aristotle. Use the *Nicomachean Ethics* II.1 line instead.
   - Most viral "Buddha" quotes aren't in the canon. Only use lines you can find in a translated sutta or the *Dhammapada*.
   - Camus: *The Myth of Sisyphus* (1942) is still under copyright. The drawing alludes to it; the app doesn't quote it.
5. Keep quotes short (≤ 30 words) so they set well on a phone screen.
6. Never repeat any of the last 3 quotes; otherwise random (D-035).
