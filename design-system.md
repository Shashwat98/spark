# Spark Design System — "Small Planet"

Tokens, components and motion specs for Spark. This is the machine-facing companion to `DESIGN.md`: exact values, copy-pasteable CSS variables, a Tailwind v4 theme, and the component anatomy. When the two disagree, fix whichever is wrong; neither silently wins.

Direction in one line: **a warm, aged-papyrus notebook with a small-planet metaphor — Fraunces for the voice, Commissioner for the work, one Egyptian-blue accent for the companion, everything drawn in a single thin line.**

---

## 1. Colour tokens

Two first-class themes. Theme is set by `data-theme="light|dark"` on `<html>`; with no attribute, follow `prefers-color-scheme`.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--paper` | `#EAD5AC` | `#21180E` | App background (always under the papyrus texture) |
| `--surface` | `rgba(252,242,220,0.60)` | `rgba(54,40,23,0.62)` | Panels: companion note, tracker groups, inputs. Translucent so the paper shows through |
| `--surface-solid` | `#F5E6C9` | `#2E2214` | Bottom sheets, toasts, menus (anything that floats over content) |
| `--ink` | `#2B1F12` | `#EEE0C4` | Primary text, line art, icons, selected-state fills |
| `--ink-muted` | `#5E4B31` | `#B39C7A` | Secondary text, meta, inactive tabs, labels |
| `--ink-dim` | `#9C8A6C` | `#6E604B` | Disabled text only (exempt from contrast; never for information) |
| `--line` | `#D0B583` | `#3E3222` | Hairline dividers, decorative rules (1px) |
| `--line-strong` | `#796545` | `#86735A` | Borders of interactive controls (chips, inputs, steppers) — meets 3:1 |
| `--accent` | `#244E86` | `#8EB1E3` | Egyptian blue. **Only** the companion's voice, AI suggestions, suggested links, the "now" marker, focus ring |
| `--accent-soft` | `rgba(36,78,134,0.10)` | `rgba(142,177,227,0.14)` | Background of suggestion cards |
| `--attention` | `#8A4B12` | `#E0A868` | Rare: sync conflict, export failure. Not for missed days or unfinished tasks — ever |
| `--on-ink` | `#EAD5AC` | `#21180E` | Text/icon on an ink-filled button |
| `--vignette` | `rgba(140,85,30,0.26)` | `rgba(0,0,0,0.40)` | Edge darkening of the page |
| `--scrim` | `rgba(43,31,18,0.32)` | `rgba(0,0,0,0.50)` | Behind an open sheet or dialog (SCREENS.md §3.2; added in P1-10) |

**Chosen colours** (P3-14, D-114): what a goal or a read calendar can be given by hand, for its blocks on the calendar grid. Nothing chosen shows in `--line-strong`.

| Token | Light | Dark | Contrast on paper (light / dark) |
|---|---|---|---|
| `--hue-ochre` | `#544300` | `#B38123` | 6.7 / 5.1 |
| `--hue-malachite` | `#107468` | `#0C8872` | 3.9 / 4.0 |
| `--hue-fig` | `#7853B0` | `#896AB9` | 4.0 / 4.0 |
| `--hue-lotus` | `#62194D` | `#E78AB4` | 8.3 / 7.2 |

Every pair is at least 16 apart (OKLab × 100) in ordinary sight and 9.9 with red-green colour blindness, and they were kept away from `--accent` and `--attention`. They're for a block's edge or border and a 20% tint behind ink text, never for text, never for a state, and the goal's or event's name is always written with them.

There is no red, no green "success", and no orange "warning". Status is carried by words and line icons.

### Measured contrast (WCAG 2.x, against flat paper / composited surface)

| Pair | Light | Dark |
|---|---|---|
| ink | 11.2 / 13.0 | 13.4 / 11.9 |
| ink-muted | 5.78 / 6.75 | 6.62 / 5.87 |
| accent | 5.82 / 6.79 | 7.95 / 7.05 |
| attention | 4.72 / 5.51 | 8.30 / 7.36 |
| line-strong (non-text, needs 3:1) | 3.89 / 4.53 | 3.84 / 3.40 |
| on-ink on ink button | 11.2 | 13.4 |

`--line` (≈1.4:1) is decorative only. Any control whose boundary is the only thing telling you it's a control uses `--line-strong`.

### Measured on the textured paper (P1-09, 2026-10-22)

The texture's age mottling darkens light paper locally by more than the ~15% first assumed, so the light `--ink-muted` (`#6B5638` → `#5E4B31`) and `--line-strong` (`#86704C` → `#796545`) were darkened along their own hue until they pass on 99% of paper pixels (D-046). Dark theme passed unchanged.

Method: screenshots of the bare paper (`/styleguide?probe=paper`: texture + vignette, no content) at 360×800 and 1280×800, then the contrast of each colour against every pixel where text can sit (inside the 22 px gutter on the phone; the 880 px content column on desktop). Pass = the requirement holds at the 1st percentile (the darkest 1% of pixels for light paper, the lightest 1% for dark); a glyph covers many pixels, so this is conservative.

| Colour | Theme | Flat paper | Textured, 1st percentile (360 / 1280) | Darkest single pixel |
|---|---|---|---|---|
| ink-muted (needs 4.5) | light | 5.78 | 4.51 / 4.66 | 3.61 |
| ink-muted | dark | 6.62 | 6.33 / 6.35 | 5.47 |
| line-strong (needs 3) | light | 3.89 | 3.03 / 3.13 | 2.43 |
| line-strong | dark | 3.84 | 3.67 / 3.68 | 3.17 |
| accent (needs 4.5) | light | 5.82 | 4.54 / 4.69 | 3.64 |
| accent | dark | 7.95 | 7.59 / 7.62 | 6.57 |

The single darkest pixels sit in the mottle blotches near the vignetted edges. If text there ever looks weak, soften `--tex-mottle` rather than darkening the inks further.

---

## 2. Typography

Two families. Self-host both (the PWA must render offline): `@fontsource-variable/fraunces` (with the SOFT and WONK axes) and `@fontsource-variable/commissioner`.

- **Fraunces** — the voice. Greeting, quotes, the companion, numeric readouts, empty states. Always `SOFT 100`. `WONK 1` for headings and the companion's italic; `WONK 0` for long quotes (more legible).
- **Commissioner** — the work. Every label, row, control, input, tab and body paragraph. Use `font-variant-numeric: tabular-nums` for numbers in rows.

| Token | Family | Size / line-height | Weight | Extras | Use |
|---|---|---|---|---|---|
| `type-quote` | Fraunces | 31 / 1.20 | 360 | opsz 72, SOFT 100, WONK 0, `text-wrap: balance`, letter-spacing −0.01em | Loading-screen quote |
| `type-display` | Fraunces | 32 / 1.04 | 400 | opsz 96, SOFT 100, WONK 1, −0.015em | Greeting, screen titles |
| `type-heading` | Fraunces | 24 / 1.15 | 400 | SOFT 100, WONK 1 | Page titles (Journal, Review), desktop section titles |
| `type-companion` | Fraunces italic | 19 / 1.32 | 400 | SOFT 100, WONK 1, colour `--accent` | Anything the companion says |
| `type-value` | Fraunces | 28 / 1.0 | 400 | SOFT 100, unit in Commissioner 13 muted | Tracker readouts ("7½ h") |
| `type-title` | Commissioner | 15 / 1.3 | 600 | — | Tracker names, card titles |
| `type-body` | Commissioner | 16 / 1.45 | 400 | — | Rows, task text, paragraphs, inputs (16 prevents mobile zoom) |
| `type-body-s` | Commissioner | 14 / 1.45 | 400 | — | Chip labels, secondary rows |
| `type-meta` | Commissioner | 13 / 1.4 | 400 | colour `--ink-muted` | "Tomorrow · Practice scales", loading status |
| `type-caption` | Commissioner | 12 / 1.35 | 400 | colour `--ink-muted` | Area tags, "3 days this week · best run 12" |
| `type-tab` | Commissioner | 11 / 1.2 | 400 (600 active) | — | Tab-bar labels only; always paired with an icon |
| `type-journal` | Fraunces | 19 / 1.6 | 380 | opsz 24, SOFT 100, WONK 0 | Journal editor body (long-form, serif) |
| `type-page` | Fraunces | 28 / 1.12 | 400 | SOFT 100, WONK 1 | A note or idea page's title (SCREENS §6.2; added in P2-14) |

Express sizes in `rem` (base 16px) so system font scaling works. Nothing below 11px; only tab labels at 11.

---

## 3. Spacing, radii, elevation, motion

**Spacing (px):** `4, 8, 12, 16, 22, 24, 32, 40, 56, 104`
- Screen gutter: **22**
- Gap between major sections on Today: **24**
- Panel padding: **14 × 16** (vertical × horizontal)
- Row min-height: **52** (task), tap targets **≥ 44 × 44** always

**Radii:** `--r-s: 8px` (small controls on desktop), `--r-m: 14px` (status pill when wrapped), `--r-l: 22px` (panels, sheets' top corners), `--r-full: 999px` (chips, buttons, inputs, round steppers). Default stance is round: the planet metaphor.

**Elevation:** two levels only.
- `e0` — the page. Paper + texture + vignette. Panels sit *in* the paper (translucent `--surface`, no border, no shadow).
- `e1` — floating: bottom sheet, toast, menu. `--surface-solid`, plus `--shadow-e1`: light `0 -6px 24px rgba(70,40,10,0.14)`, dark `0 -6px 24px rgba(0,0,0,0.45)`. The shadow is the only one in the app.

**Motion:**

| Token | Value | Use |
|---|---|---|
| `--dur-quick` | 160ms | Press, toggle, check |
| `--dur-move` | 260ms | Sheet open/close, tab change |
| `--dur-calm` | 600ms | Reveals, a suggestion arriving |
| `--ease` | `cubic-bezier(.4,0,.2,1)` | Default — no overshoot, no spring, no bounce |
| Loader loops | planet 90s, step 2.73s, roll 7.29s | See §6 |

`@media (prefers-reduced-motion: reduce)`: all loops stop on a still frame, transitions drop to opacity-only fades of at most 120ms (D-036).

---

## 4. CSS variables (drop-in)

```css
/* tokens.css — Spark "Small Planet" */
:root {
  color-scheme: light;
  --paper: #EAD5AC;
  --surface: rgba(252,242,220,0.60);
  --surface-solid: #F5E6C9;
  --ink: #2B1F12;
  --ink-muted: #5E4B31;
  --ink-dim: #9C8A6C;
  --line: #D0B583;
  --line-strong: #796545;
  --accent: #244E86;
  --accent-soft: rgba(36,78,134,0.10);
  --attention: #8A4B12;
  --on-ink: #EAD5AC;
  --hue-ochre: #544300;
  --hue-malachite: #107468;
  --hue-fig: #7853B0;
  --hue-lotus: #62194D;
  --vignette: rgba(140,85,30,0.26);
  --scrim: rgba(43,31,18,0.32);
  --shadow-e1: 0 -6px 24px rgba(70,40,10,0.14);

  /* papyrus texture strengths (see §5) */
  --tex-fiber-rgb: 0.42 0.27 0.10;
  --tex-mottle-rgb: 0.55 0.33 0.10;
  --tex-fiber-h: 0.17;
  --tex-fiber-v: 0.12;
  --tex-mottle: 0.32;

  --font-display: "Fraunces Variable", "Fraunces", Georgia, serif;
  --font-ui: "Commissioner Variable", "Commissioner", system-ui, sans-serif;

  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-gutter: 22px; --space-5: 24px; --space-6: 32px; --space-7: 40px;
  --space-8: 56px;
  --tap: 44px;

  --r-s: 8px; --r-m: 14px; --r-l: 22px; --r-full: 999px;

  --dur-quick: 160ms; --dur-move: 260ms; --dur-calm: 600ms;
  --ease: cubic-bezier(.4,0,.2,1);
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --paper: #21180E;
  --surface: rgba(54,40,23,0.62);
  --surface-solid: #2E2214;
  --ink: #EEE0C4;
  --ink-muted: #B39C7A;
  --ink-dim: #6E604B;
  --line: #3E3222;
  --line-strong: #86735A;
  --accent: #8EB1E3;
  --accent-soft: rgba(142,177,227,0.14);
  --attention: #E0A868;
  --on-ink: #21180E;
  --hue-ochre: #B38123;
  --hue-malachite: #0C8872;
  --hue-fig: #896AB9;
  --hue-lotus: #E78AB4;
  --vignette: rgba(0,0,0,0.40);
  --scrim: rgba(0,0,0,0.50);
  --shadow-e1: 0 -6px 24px rgba(0,0,0,0.45);
  --tex-fiber-rgb: 0.93 0.80 0.58;
  --tex-mottle-rgb: 0 0 0;
  --tex-fiber-h: 0.07;
  --tex-fiber-v: 0.05;
  --tex-mottle: 0.35;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --paper: #21180E; --surface: rgba(54,40,23,0.62); --surface-solid: #2E2214;
    --ink: #EEE0C4; --ink-muted: #B39C7A; --ink-dim: #6E604B;
    --line: #3E3222; --line-strong: #86735A;
    --accent: #8EB1E3; --accent-soft: rgba(142,177,227,0.14);
    --attention: #E0A868; --on-ink: #21180E;
    --hue-ochre: #B38123; --hue-malachite: #0C8872; --hue-fig: #896AB9; --hue-lotus: #E78AB4;
    --vignette: rgba(0,0,0,0.40); --scrim: rgba(0,0,0,0.50); --shadow-e1: 0 -6px 24px rgba(0,0,0,0.45);
    --tex-fiber-rgb: 0.93 0.80 0.58; --tex-mottle-rgb: 0 0 0;
    --tex-fiber-h: 0.07; --tex-fiber-v: 0.05; --tex-mottle: 0.35;
  }
}

html { background: var(--paper); color: var(--ink); font-family: var(--font-ui); }
body {
  margin: 0;
  background-color: var(--paper);
  background-image: radial-gradient(130% 95% at 50% 38%, transparent 52%, var(--vignette) 100%);
  background-attachment: fixed;
}
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation: none !important;
    transition-property: opacity !important;
    transition-duration: 120ms !important;
  }
}
```

## 5. Tailwind v4 theme

Keep `tokens.css` as the source of truth; Tailwind maps onto it so theme switching stays a CSS-variable concern.

```css
/* app.css */
@import "tailwindcss";
@import "./tokens.css";

@custom-variant dark (&:where([data-theme="dark"], [data-theme="dark"] *));

@theme inline {
  --color-paper: var(--paper);
  --color-surface: var(--surface);
  --color-surface-solid: var(--surface-solid);
  --color-ink: var(--ink);
  --color-ink-muted: var(--ink-muted);
  --color-ink-dim: var(--ink-dim);
  --color-line: var(--line);
  --color-line-strong: var(--line-strong);
  --color-accent: var(--accent);
  --color-accent-soft: var(--accent-soft);
  --color-attention: var(--attention);
  --color-on-ink: var(--on-ink);
  --color-hue-ochre: var(--hue-ochre);
  --color-hue-malachite: var(--hue-malachite);
  --color-hue-fig: var(--hue-fig);
  --color-hue-lotus: var(--hue-lotus);

  --font-display: var(--font-display);
  --font-ui: var(--font-ui);

  --radius-s: var(--r-s);
  --radius-m: var(--r-m);
  --radius-l: var(--r-l);

  --spacing-gutter: var(--space-gutter);
  --spacing-tap: var(--tap);

  --shadow-e1: var(--shadow-e1);
  --ease-calm: var(--ease);
}

/* Type utilities */
@utility type-quote     { font-family: var(--font-display); font-size: 1.9375rem; line-height: 1.2;  font-weight: 360; letter-spacing: -0.01em; font-variation-settings: "SOFT" 100, "WONK" 0, "opsz" 72; text-wrap: balance; }
@utility type-display   { font-family: var(--font-display); font-size: 2rem;      line-height: 1.04; font-weight: 400; letter-spacing: -0.015em; font-variation-settings: "SOFT" 100, "WONK" 1, "opsz" 96; }
@utility type-heading   { font-family: var(--font-display); font-size: 1.5rem;    line-height: 1.15; font-weight: 400; font-variation-settings: "SOFT" 100, "WONK" 1; }
@utility type-companion { font-family: var(--font-display); font-style: italic; font-size: 1.1875rem; line-height: 1.32; color: var(--accent); font-variation-settings: "SOFT" 100, "WONK" 1; text-wrap: pretty; }
@utility type-value     { font-family: var(--font-display); font-size: 1.75rem;   line-height: 1;    font-weight: 400; font-variation-settings: "SOFT" 100; }
@utility type-journal   { font-family: var(--font-display); font-size: 1.1875rem; line-height: 1.6;  font-weight: 380; font-variation-settings: "SOFT" 100, "WONK" 0, "opsz" 24; }
@utility type-page      { font-family: var(--font-display); font-size: 1.75rem;   line-height: 1.12; font-weight: 400; font-variation-settings: "SOFT" 100, "WONK" 1; }
@utility type-title     { font-family: var(--font-ui); font-size: 0.9375rem; line-height: 1.3;  font-weight: 600; }
@utility type-body      { font-family: var(--font-ui); font-size: 1rem;      line-height: 1.45; }
@utility type-body-s    { font-family: var(--font-ui); font-size: 0.875rem;  line-height: 1.45; }
@utility type-meta      { font-family: var(--font-ui); font-size: 0.8125rem; line-height: 1.4;  color: var(--ink-muted); }
@utility type-caption   { font-family: var(--font-ui); font-size: 0.75rem;   line-height: 1.35; color: var(--ink-muted); }
@utility type-tab       { font-family: var(--font-ui); font-size: 0.6875rem; line-height: 1.2; }
```

---

## 6. Illustration and motion specs

### Line language
- Single strokes, even weight: **1.4 units in a 340-unit-wide viewBox** (renders ≈1.6px at 390px wide). Icons: **1.5px on a 24 grid**.
- `stroke-linecap: round; stroke-linejoin: round; fill: none; stroke: currentColor`.
- No shading, no hatching, no gradients, no faces. The one permitted fill is **occlusion**: the boulder is filled with `--paper` at 92% so things behind it (shrubs) are hidden.
- Vocabulary: planet arc, boulder (plain circle), figure, shrubs/saplings/tufts/pebbles, a small moon with a dotted orbit. Reuse these for empty states and onboarding; don't add new metaphors (no rockets, telescopes or stars-as-confetti).

### Papyrus texture
One fixed layer behind the whole app, `position: fixed; inset: 0; pointer-events: none; z-index: 0`. Three stacked SVG `feTurbulence` layers:

| Layer | `baseFrequency` | `numOctaves` | Colour matrix (rgb fixed; alpha = k·R + o) | Opacity |
|---|---|---|---|---|
| Mottle (age stains) | `0.011` | 4 | rgb `--tex-mottle-rgb`, k 1.8, o −0.7 | `--tex-mottle` |
| Horizontal fibres | `0.005 0.32` | 2 | rgb `--tex-fiber-rgb`, k 2.4, o −1.15 | `--tex-fiber-h` |
| Vertical fibres | `0.32 0.005` | 2 | rgb `--tex-fiber-rgb`, k 2.4, o −1.15 | `--tex-fiber-v` |

Matrix string: `0 0 0 0 R  0 0 0 0 G  0 0 0 0 B  k 0 0 0 o`. feTurbulence is expensive to repaint: either render the SVG once into a fixed layer that never scrolls, or pre-render it at build time to a 1024px WebP per theme and tile it. Never put the filter on scrolling content.

### Loading screen — the Sisyphus treadmill
**Concept:** Sisyphus stays fixed mid-slope, stepping and pushing. The planet turns beneath him, right to left, so shrubs come over the summit and drift down past him. The boulder rolls. He never arrives, and that's fine.

**Geometry** (SVG `viewBox="0 0 340 270"`, rendered full-width, bottom-anchored, 390 × 310 on mobile):
- Planet: circle `cx 290.7, cy 524.7, r 420` → summit at `(290.7, 104.7)`.
- Figure frame: `transform="rotate(-22.9 290.7 524.7) translate(290.7 104.7)"`. In that local frame the ground is y = 0, the figure faces +x.
- Boulder (local): `circle cx 97.3, cy -23.5, r 34`, fill `--paper` @ 0.92.
- Upper body (local):
  ```
  head      <circle cx="50" cy="-57" r="8"/>
  torso     <path d="M46 -50.5 L40 -46 L12 -31"/>
  arm 1     <path d="M40 -46 L54 -40 L67.9 -40.5"/>
  arm 2     <path d="M39 -44 L51 -35 L64.5 -32.3"/>
  ```
- Moon: `circle cx 66.5 cy 62.1 r 5`; orbit `path d="M8 120 Q170 -70 336 62"`, `stroke-dasharray: 2 5`, stroke `--ink-muted` 0.9. Static.

**Planet + shrubs:** one group, `transform-box: view-box; transform-origin: 290.7px 524.7px; animation: planet 90s linear infinite` with `to { transform: rotate(-360deg) }`. Shrubs are placed at angles (degrees from summit, clockwise) around the full circle, each drawn in local ground coordinates then rotated by its angle about the planet centre:

```
shapes (local, ground y=0):
  bush    M-9 0 C-12 -6 -7 -12 -2 -10 C0 -16 9 -15 8 -8 C13 -7 12 0 8 0
  tall    M-5 0 C-8 -8 -4 -17 0 -19 C4 -17 8 -8 5 0 M0 0 L0 -9
  sapling M0 0 L0 -14 M0 -6 L-5 -11 M0 -9 L5 -14 M0 -12 L-3 -16
  tuft    M-4 0 L-6 -5 M0 0 L0 -7 M4 0 L6 -5
  pebble  M-4 0 Q-3 -3 0 -3 Q3 -3 4 0

placements [angle, shape]:
  [-2,bush] [9,tuft] [21,sapling] [33,pebble] [44,bush] [58,tuft] [71,tall] [85,pebble]
  [97,bush] [112,tuft] [126,sapling] [140,bush] [155,pebble] [170,tall] [186,tuft]
  [199,bush] [214,sapling] [229,pebble] [243,bush] [258,tuft] [272,tall] [287,bush]
  [301,pebble] [316,sapling] [330,tuft] [344,bush]
```
Stroke 1.15. Draw shrubs before the figure group so the boulder occludes them.

**Legs — no foot-skate.** Ground speed = 2π·420 / 90s ≈ 29.3 units/s. Stance is 60% of a 48-unit stride → cycle **T = 2.73s**. Two identical legs, the second offset by −T/2 (−1.365s). `linear` timing so the planted foot moves at exactly ground speed. Keyframes (local frame; hip → knee → ankle → toe):

```
  0%  M12 -31 L31.9 -21.6 L26 0.6 L32.5 0.6
 15%  M12 -31 L28.9 -16.9 L14 0.6 L20.5 0.6
 30%  M12 -31 L21.7 -11.3 L2 0.6 L8.5 0.6
 45%  M12 -31 L10.9 -9 L-10 0.6 L-3.5 0.6
 60%  M12 -31 L-3.8 -15.7 L-22 0.6 L-15.5 2.8      (toe-off)
 70%  M12 -31 L7.6 -9.4 L-15 -5.1 L-8.5 -2.9       (swing)
 80%  M12 -31 L24.4 -12.8 L2 -7.4 L8.5 -5.2
 90%  M12 -31 L32.7 -23.5 L19 -5.1 L25.5 -2.9
100%  = 0%
```
Derived by two-bone IK (thigh 22, shin 23, knee forward). If you change hip height or stride, recompute — don't eyeball.

**Implementation:** CSS `d: path()` keyframes work in Chrome/Android (the PWA's target) and Firefox but not reliably in Safari. For production, interpolate these keyframes in JS (`requestAnimationFrame`, linear lerp of the 8 coordinates) and write the `d` attribute — one code path everywhere.

**Boulder roll:** `rotate(360deg)` every **7.29s** (= 90 × 34/420), clockwise, origin at the boulder centre. It's a plain circle, so the roll is invisible today; keep it so a future mark or texture rolls correctly.

**Body bob:** upper-body group `translateY(0 → 1px → 0)`, period T/2 = 1.365s, ease-in-out.

**Behaviour:** on every cold start (D-058), `index.html` paints frame 1 before the app loads; the loader replaces it in place (only the quote and hint fade in, over `--dur-calm`) and holds until 8s after that first frame (D-059), or until the app is ready if later. A per-device Settings switch, "Sisyphus when Spark opens" (on by default), turns this off. Other waits (sync after a long offline period, slow AI wait, and cold starts with the switch off) fade it in after ~400ms and hold at least ~2.5s (D-035). Tap anywhere dismisses into whatever has loaded. Under reduced motion: no loops; show `sisyphus-frame-1-contact.svg` (near leg at 0%, far leg at 50%, planet at 0°). The four key frames and two build layers are in `frontend/src/assets/sisyphus/`, with their own README.

**Quote block:** centred, `type-quote`, then `{who} · {work}` (Commissioner 14/500, work in Fraunces italic), then the translator line in `type-caption`. A status line in `--accent` ("Waking the laptop…") and "Tap anywhere to continue" in `type-meta` sit low on the planet's surface.

**Quote set (rotate one per launch, avoid repeating the last 3):**
- "Men are disturbed not by the things which happen, but by the opinions about the things." · Epictetus, *Enchiridion* 5 (tr. George Long)
- "We become just by doing just acts, temperate by doing temperate acts, brave by doing brave acts." · Aristotle, *Nicomachean Ethics* II.1 (tr. W. D. Ross)
- "All that we are is the result of what we have thought." · The Buddha, *Dhammapada* 1 (tr. F. Max Müller)

The full verified set (14 quotes, with sources) is `frontend/src/content/quotes.json` (D-049). Extend only with public-domain translations; store the fields in `docs/DESIGN_WORKFLOW.md` (`text`, `author`, `work`, `locator`, `translator`, `edition`, `verified`; D-035).

---

## 7. Components

All controls: min 44 × 44 hit area, `:focus-visible` ring in `--accent`, transitions `--dur-quick --ease`.

**Button**
- *Primary:* ink-filled circle (icon, 50px) or pill (text, height 48, padding 0 20), text `--on-ink`. One per screen at most; on Today it's the capture "+".
- *Secondary:* transparent, 1px `--line-strong`, `--r-full`, text `--ink`.
- *Ghost:* text only, `--ink`, underline on hover (desktop).
- *AI action, unavailable:* `disabled`, 1px **dashed** `--line-strong`, text `--ink-dim`, followed inline by a `type-caption` reason ("Needs the laptop"). Never an error colour, never hidden.

**Input**
- Quick-log: pill, height 50, `--surface` background, 1px `--line-strong`, Commissioner 16, placeholder "What happened?" in `--ink-muted`. Saves on Enter, works offline.
- Text field: same, `--r-l` corners for multi-line.

**Chip / choice**
- Height 44, `--r-full`, 1px `--line-strong`, `type-body-s`. Selected = `--ink` fill, `--on-ink` text, `aria-pressed="true"`. Quick-amount chips ("15 min · 30 · 45 · Other") share the row equally (`flex: 1`).

**Stepper**
- Round 44px `−` / `+` buttons (1px `--line-strong`) around a `type-value` readout with the unit in Commissioner 13 muted.

**Moon-phase scale (1–5)**
- Five 44px round buttons; each shows a 22px moon: 1 new (outline only) → 2 crescent → 3 half → 4 gibbous → 5 full (lit part filled `--ink`). Selected has a 1px `--ink` ring. `role="group"` + `aria-label="Sleep quality, 3 of 5"`; each button `aria-label="Quality n"`. Moon paths (24 grid, r 10):
  ```
  2  M12 2 A10 10 0 0 1 12 22 A6 10 0 0 0 12 2 Z
  3  M12 2 A10 10 0 0 1 12 22 Z
  4  M12 2 A10 10 0 0 1 12 22 A6 10 0 0 1 12 2 Z
  5  M12 2 A10 10 0 0 1 12 22 A10 10 0 0 1 12 2 Z
  ```
  Use it for any 1–5 scale (sleep quality, energy, mood, "felt"). Don't relabel the phases with emoji or faces.

**Panel** (replaces "card")
- `--surface`, `--r-l`, padding 14 × 16, no border, no shadow. Groups a tracker or the companion note. Never in a uniform grid; stack them in a single column with 6–8px between panels of one group, 24px between groups.

**Task row ("today's path")**
- A 1px `--line` vertical line runs through the left 44px column; each task is an 18px outline circle *on* the line (its own 44px button), filled `--paper` so the line breaks behind it. Text `type-body`, area in `type-caption`. Completed: circle fills `--ink` with a check stroked in `--on-ink`, text goes `--ink-muted`, no strikethrough. Upcoming recurring items appear as an 8px muted dot with `type-meta` text ("Tomorrow · Practice scales 20 min").

**Consistency line**
- `type-caption`: "3 days this week · best run 12". Never a streak counter that resets, never "0 days".

**Day dial** (Today header, 128px)
- 24h ring (`--line` 1px, r 70 in a 160 box), midnight at the bottom, noon at the top; ticks at 00/06/12/18 in `--ink-muted`. Sleep drawn as a 3px `--ink` arc at r 62. "Now" is a 4.5px `--accent` dot on the ring; centre shows the time in Fraunces 22 and "NOW" in Commissioner 9 tracking 1. Logged duration events may add short 3px arcs; nothing else.

**Status pill**
- Inline, `type-caption`, `--ink-muted`, a 6px outline dot + text. States and exact copy:
  - Synced → "Synced"
  - Offline → "Laptop offline · capture still works · 3 waiting to sync" (wraps; `--r-m` when multi-line)
  - Syncing → "Syncing 3…"
  - AI working → "Finding connections…" with the dot replaced by a slowly orbiting 6px dot (accent), non-blocking
  - Problem (rare: sync conflict, export failed; dev state `?state=error`) → dot and text in `--attention`, e.g. "Sync paused · 2 changes need a look" (D-036)
- `role="status"`, polite.

**Suggestion card** (companion proposals: suggested links, distilled notes, memory items)
- `--accent-soft` background, `--r-l`, 1px dashed `--accent` border, the companion mark (moon + dotted orbit, 22px, accent) top-left, `type-companion` reason, actions as secondary buttons: **Keep · Edit · Dismiss**. Dashed = "not yet yours". Once kept, it becomes a normal panel/link (solid, ink).

**Bottom sheet**
- `--surface-solid`, top corners `--r-l`, `--shadow-e1`, 36 × 4 grab handle in `--line-strong`, opens over `--dur-move` with `--ease`. Quick capture opens here with type chips: Thought · Link · PDF · Quick log · Task.

**Tab bar**
- 6 equal columns, height 62: Today · Calendar · Track · Brain · Journal · More. Icon 22 + `type-tab`. Active: `--ink`, 600. Inactive: `--ink-muted`. No pill highlight, no badge counts.

**Toast**
- Above the dock, `--surface-solid`, `--r-full`, `--shadow-e1`, `type-body-s`, auto-hides after 5s (the Undo window; D-036), always offers Undo for destructive or AI-applied changes. Example: "Saved · syncs when the laptop's back".

**Empty state**
- One line illustration in the planet vocabulary (e.g. a pebble and a sapling on an arc), one Fraunces 24 line, one Commissioner 14 line, one secondary button. Example (Tracker builder): illustration of an empty arc with a single sapling; "Nothing growing here yet." / "Describe what you'd like to track and I'll sketch a structure you can edit." / [Describe it].

**Icons** (24 grid, 1.5 stroke, round caps, `currentColor`)
```
today    M3 17h18 M7 17a5 5 0 0 1 10 0 M12 4v3 M5.6 8.6l1.5 1.5 M18.4 8.6l-1.5 1.5
track    M5 19v-7 M12 19V5 M19 19v-10
brain    circles (6,7) (18,6) (12,18) r2.2 + M8.1 7.6l7.7-1.2 M7 9l4 7 M17 8.1l-4 7.8
journal  M5 5.5A1.5 1.5 0 0 1 6.5 4H18v14H6.5A1.5 1.5 0 0 0 5 19.5z M5 19.5A1.5 1.5 0 0 0 6.5 21H18 M9 8h5
more     circles (5,12) (12,12) (19,12) r1.3
plus     M12 5v14 M5 12h14
companion (accent, 1.3 stroke): circle (9,14) r5 + M3 9.5A11 11 0 0 1 21 7 (dasharray 1.5 3) + circle (20,6) r1.6
```
For anything else, Lucide is an acceptable base **only** after restroking to 1.5 and removing fills. Never a sparkle/wand for AI.

**Brain graph node vocabulary** (outline only, 1.4 stroke)
| Type | Shape |
|---|---|
| Idea | circle |
| Note | rounded square |
| Paper / source | square with a folded corner |
| Topic | small planet: circle with a horizon arc |
| Goal | diamond |
| Journal entry | circle with an inner dot |

Links: solid `--ink` 1px (kept), **dashed `--accent` 1px (suggested)**, with the AI's one-line reason in `type-companion` on tap/hover and Keep/Dismiss. Default view is the local 1–2 hop graph, never the global hairball.
