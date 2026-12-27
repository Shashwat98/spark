# DESIGN.md — Spark

The code is built against this file. Exact token values, the Tailwind theme, component anatomy and the loading-animation geometry live in `design-system.md`; this file states the rules and the reasons. If the two ever disagree, flag it rather than picking one.

Direction: **Small Planet.** A warm, aged-papyrus notebook, a quiet small-planet metaphor, one hand drawing everything in thin line.

---

## 1. Visual theme and atmosphere

Spark is a companion, not a coach with a clipboard. The atmosphere is **a well-kept paper notebook on a small planet**: warm, unhurried and curious, with the night sky implied rather than shown.

- **Paper.** Every screen sits on warm, aged papyrus: a golden parchment ground with crossed fibre streaks (horizontal and vertical, like layered papyrus strips), faint age mottling and a soft darker edge. Dark mode is the same paper at night: deep umber with faint golden fibres. The texture is atmosphere, never decoration you notice while reading.
- **The small planet.** Space and physics appear as one gentle metaphor: the ground is the curve of a tiny planet, time is an orbit, a 1–5 scale is the phases of the moon. That's the whole vocabulary. It's there to make the app feel curious, not themed.
- **One hand.** Illustrations, icons and graph shapes are single, even-weight outline strokes with round caps and no fills or shading. The Sisyphus loader sets the style.
- **Sisyphus.** The first thing you see when loading takes a moment: he pushes his boulder up the planet's curve while the planet turns beneath him and shrubs drift past. He never arrives, and that's fine. It's the app's thesis: steady effort, no failure state.
- **Voice.** The companion speaks in Fraunces italic in Egyptian blue: warm, brief and accepting ("Welcome back. No catching up needed: let's just log today."). The app itself speaks in plain Commissioner.
- **Quiet by default, rich on demand.** Today is light and fast. Depth (graphs, patterns, research) is one deliberate tap away, never pushed onto the home screen.

## 2. Colour palette and roles

A warm neutral palette with **one accent**. Values are in `design-system.md` §1; roles here.

| Role | Light | Dark | Rule |
|---|---|---|---|
| Paper | `#EAD5AC` | `#21180E` | Always under the papyrus texture and vignette. |
| Surface | translucent cream | translucent umber | Panels let the paper show through. No opaque white cards. |
| Surface (solid) | `#F5E6C9` | `#2E2214` | Only for things that float: sheets, toasts, menus. |
| Ink | `#2B1F12` | `#EEE0C4` | Text, line art, icons, selected fills. |
| Ink muted | `#5E4B31` | `#B39C7A` | Meta, labels, inactive tabs. |
| Line | `#D0B583` | `#3E3222` | Decorative dividers only (≈1.4:1). |
| Line strong | `#796545` | `#86735A` | Borders that identify controls (≥3:1). |
| **Accent: Egyptian blue** | `#244E86` | `#8EB1E3` | **Only** for the companion: its words, its suggestions, suggested links (dashed), the "now" marker, and the focus ring. If it isn't from the companion or about focus, it isn't blue. |
| Accent soft | blue at 10% | blue at 14% | Suggestion-card background. |
| Attention | `#8A4B12` | `#E0A868` | Rare system problems (sync conflict, export failed). Never for missed days, skipped logs or unfinished tasks. |

Why Egyptian blue: it's the pigment that historically sits on papyrus. It stays clearly separate from the warm ground, and it passes contrast in both themes (5.8:1 light, 8.0:1 dark). Ochre or brass vanish on parchment.

**No red, anywhere.** No green "success" or orange "warning" either. State is communicated with words, line icons and position.

## 3. Typography rules

Two families, self-hosted for offline use: **Fraunces** (variable, with SOFT and WONK axes) and **Commissioner** (variable).

- **Fraunces is the voice.** Use it for the greeting, loading quotes, everything the companion says (italic, accent colour), numeric readouts ("7½ h"), page titles, empty-state lines and journal body text. Always set `SOFT 100`. Use `WONK 1` for headings and companion italic, and `WONK 0` for long quotes and journal text.
- **Commissioner is the work.** Every label, row, control, input, tab and paragraph of UI copy. Tabular numerals in rows.
- **Scale** (px, base 16, set in rem): quote 31/1.2 · display 32/1.04 · heading 24/1.15 · companion 19/1.32 italic · value 28/1 · journal 19/1.6 · title 15/1.3 semibold · body 16/1.45 · body-s 14 · meta 13 · caption 12 · tab 11 (tab labels only, always with an icon).
- **Hierarchy comes from family and size, not weight.** Fraunces stays at 360–400 weight, and Commissioner uses 400, with 600 only for tracker titles and the active tab.
- **Copy is sentence case.** No ALL-CAPS headings. The one exception is the tiny "NOW" in the day dial.
- **Inputs are 16px** so Android doesn't zoom on focus.
- **Text wrapping:** `text-wrap: balance` for centred quotes and `pretty` for the companion's notes.
- **Typesetting:** use real typographic characters: curly quotes, ’, ·, …, −, ½.

## 4. Component styling

Full anatomy and sizes are in `design-system.md` §7. Stance:

- **Round, soft, translucent.** Controls are pills and circles (the planet), panels are 22px-radius translucent surfaces with no border and no shadow. Everything sits *in* the paper.
- **Buttons.** There's one primary per screen: an ink-filled circle or pill (on Today, the capture "+"). Secondary buttons are transparent with a `line-strong` hairline. AI actions that can't run (laptop offline) stay visible: disabled, with a dashed outline in `ink-dim` and a short reason beside them ("Needs the laptop"). They're never hidden and never shown as an error.
- **Logging controls are tap-first.**
  - **Number trackers:** a round −/+ stepper around a Fraunces readout.
  - **Duration trackers:** quick-amount chips ("15 min · 30 · 45 · Other").
  - **Choice trackers:** chips, with the selected one filled in ink.
  - **Any 1–5 scale:** the moon-phase control, from new moon to full.
  - **One-line text:** an inline field.
  - Every control is at least 44 × 44px.
- **Today's path.** Tasks are points on a thin vertical line. Tap the point to complete it: it fills with ink, the text mutes, and there's no strikethrough and no celebration.
- **Day dial.** A 24-hour ring in the Today header showing last night's sleep as an arc, with "now" as a blue dot. It's informative, not decorative: don't add rings.
- **Consistency is counted, never broken.** Show "3 days this week · best run 12", never a streak that resets to zero. Gamification (XP and area level) is a single quiet caption line, can be switched off per area, and has no confetti, badges or progress bars on Today.
- **Suggestion card.** This is the companion's proposal: a soft blue background, a dashed blue border, the companion mark, a one-line reason in companion italic, then Keep · Edit · Dismiss. Dashed means "not yours yet". Once kept, it becomes ordinary solid ink.
- **Status pill.** A small outline dot and words, in muted colour: "Synced" · "Laptop offline · capture still works · 3 waiting to sync" · "Syncing 3…" · "Finding connections…" (the dot slowly orbits). It's always non-blocking and announced politely to screen readers.
- **Bottom sheet.** A solid surface with a top radius of 22, the only shadow in the app, and a grab handle. Quick capture opens here with type chips: Thought · Link · PDF · Quick log · Task.
- **Tab bar.** Today · Calendar · Track · Brain · Journal · More. Each tab is an icon plus a label. Active is ink semibold, inactive is muted. No highlight pill, no badge counts.
- **Icons.** 24 grid, 1.5 stroke, round caps, no fills, the same hand as the illustrations. The companion's mark is a small moon with a dotted orbit, never a sparkle.
- **Graph.** Node type is shown by outline shape: idea (circle), note (rounded square), paper (folded-corner square), topic (small planet), goal (diamond), journal entry (dotted circle). Kept links are solid ink; suggested links are dashed blue with the AI's reason.

## 5. Layout principles

- **One column on the phone, editorial rather than dashboard.** Today, top to bottom:
  1. Day dial beside the greeting, with the date and status pill.
  2. The companion's note.
  3. Today's path (tasks).
  4. The tracker panels.
  5. The dock.
- **Asymmetry over symmetry.** The header puts the dial left and the text right. The loading screen centres the quote but anchors the planet to the bottom edge, bleeding off-screen. Avoid centred-hero-plus-three-cards and grids of identical tiles.
- **Thumb zone.** The dock is fixed at the bottom of every screen: the quick-log field ("What happened?"), the capture button and the tab bar. Quick capture is reachable from everywhere. The top of the screen is for reading, the bottom for acting.
- **Rhythm.**
  - 22px screen gutter.
  - 24px between sections.
  - 6–8px between panels within a group.
  - 14 × 16 inside panels.
  - 52px task rows.
  - Generous empty space is intentional. Don't fill it.
- **Density on demand.** Today shows today. History, charts and research are reached by tapping a tracker or a tab, never stacked on the home screen.
- **Connection states are part of the layout.** The status pill always has a place in the header. Disabled AI actions keep their position, so nothing jumps when the laptop reconnects.

## 6. Depth and elevation

There are only two levels.

- **e0, the page.** Paper, papyrus texture, vignette. Panels are translucent surfaces in the same plane, so depth comes from tone and the paper showing through, not from shadows or borders.
- **e1, floating.** Sheets, toasts and menus use the solid surface and the single shadow token (`0 -6px 24px`, warm brown in light, black in dark). Nothing else casts a shadow.
- **Illustrated depth is 2D.** The planet curve, the moon's dotted orbit and the boulder's occlusion (it's filled with paper colour so shrubs pass behind it). No 3D, no perspective, no glows.
- **Motion is the third dimension.** Slow, physical and meaningful. The planet turns once every 90s, steps take 2.73s and the boulder rolls in time with them. Sheets glide over 260ms with no overshoot. One considered motion beats many micro-animations.
- **Texture is a fixed background layer** behind everything (z-index 0), and never moves with scroll.

## 7. Do's and don'ts

**Do**
- Welcome people back after a gap ("Welcome back. No catching up needed: let's just log today.").
- Count good days ("4 days this week", "best run: 12 days").
- Keep the accent for the companion, so blue always means "Spark is speaking or suggesting".
- Explain unavailable AI in a few words, inline, in muted text.
- Show AI work as calm, background progress ("Finding connections…") that never blocks the screen.
- Reuse the planet vocabulary (arc, boulder, moon, shrubs, orbit) for empty states and onboarding.
- Respect reduced motion: every loop has a still frame.
- Keep logging instant and offline-safe: save first, sync later, say so quietly.

**Don't**
- Use red, or any "failed / missed / overdue" state for tracking and tasks.
- Show streaks that reset to zero, nagging copy ("You haven't logged in 3 days!"), or guilt badges.
- Use purple-to-blue gradients, glowing orbs, glassmorphism, sparkle or magic-wand icons, or emoji as icons.
- Use Inter or a single neutral sans for everything.
- Build uniform card grids or dashboards of identical stat tiles.
- Let chat be the only way to do something: tap-first, chat as an option.
- Make the global graph "hairball" the default.
- Use blocking spinners or modal "please wait" for AI.
- Add new metaphors (rockets, telescopes, constellations of confetti), more rings on the dial, or extra accent colours.
- Use strikethrough on completed tasks, or confetti on completion.
- Put the papyrus filter on scrolling elements (it's costly to repaint).

## 8. Responsive behaviour

- **Phone (360–599px, primary).** Design at 390; it must hold at 360 and 412.
  - Single column and the fixed dock as above.
  - At 360, chip rows keep equal widths and labels may drop to `body-s`. The status pill wraps to two lines rather than truncating.
  - The day dial shrinks to 112px below 375.
- **Tablet (600–1023px).**
  - Tab bar becomes a bottom bar with wider spacing.
  - Today becomes two columns: dial, companion and path on the left, trackers on the right.
  - Sheets become centred dialogs, max 560px.
- **Desktop (≥1024px; designed at 1280–1440).**
  - The tab bar becomes a left rail (icon + label, 88px), and quick capture becomes a persistent field at the top of the main column plus a keyboard shortcut.
  - Reading content (journal, notes, reviews) has a max width of 680px.
  - Brain: the graph fills the main area, and the selected node opens in a 380px right panel.
  - The day dial grows to 160px.
  - Gutters: 40px, rising to 56px at 1440.
  - The loader's planet runs full-bleed at the bottom, scaled with `viewBox`, and the quote stays at most 560px wide.
- **System font scaling.** All type is in rem. Rows grow in height, never clip. Chips wrap to a second line rather than shrinking text. At 200% scale the dock stays usable: tab labels may hide, but icons keep their accessible labels.
- **Themes.** Light and dark are both first-class. Follow the system by default and allow a manual override. Dark is tuned for journaling at night: the texture is softer, and the companion's blue is lighter but still the same hue.

## 9. Guidance for coding agents

1. **Tokens first.** Create `tokens.css` exactly as in `design-system.md` §4 and the Tailwind v4 mapping in §5. Never hard-code a hex value in a component; if a value is missing, add a token and note it in `design-system.md`.
2. **Theme switching** uses `data-theme` on `<html>`, defaulting to `prefers-color-scheme`. Store the override locally. Test every screen in both themes before calling it done.
3. **Fonts.** Self-host with `@fontsource-variable/fraunces` (including SOFT and WONK axes) and `@fontsource-variable/commissioner`, preloaded, `font-display: swap`. Google Fonts won't load offline, and the PWA must render offline.
4. **Papyrus texture.** Mount it once in the app shell as a fixed layer (spec in `design-system.md` §6), or pre-render it per theme to WebP at build time. Measure scroll performance on a mid-range Android phone. If it janks, use the pre-rendered tile.
5. **Loading screen.** Build it exactly from the geometry and keyframes in §6:
   - Planet group rotates −360° over 90s (linear) about `290.7 524.7` in the 340 × 270 viewBox.
   - Legs follow the 2.73s IK keyframes (linear, second leg at −1.365s).
   - The upper body bobs 1px every 1.365s.
   - Leg morphing: interpolate the keyframes in JS with `requestAnimationFrame` instead of relying on CSS `d: path()`, which Safari doesn't support reliably.
   - Show it on every cold start for 8s (D-059), starting from a first frame inlined in `index.html` (D-058; a Settings switch turns it off). Other waits show it only when they pass ~400ms. Tap anywhere dismisses it. Under reduced motion it's a still frame.
6. **Connection states are mandatory, not polish.** Every screen with an AI action must render three states:
   - **Normal:** the action is available.
   - **Laptop offline:** the action is disabled with an inline reason, and capture still works.
   - **AI working:** non-blocking progress in the status pill.

   Capture must write locally first and queue for sync.
7. **Accessibility gates.**
   - Text contrast at least 4.5:1, which the tokens already meet. Re-check `ink-muted` over the texture.
   - Control boundaries at least 3:1: use `line-strong`, not `line`.
   - Hit targets at least 44 × 44.
   - Real `<button>`, `<input>`, `<label>`.
   - `aria-label` on icon-only buttons.
   - `role="group"` with a value label on the moon scale.
   - `role="status"` on the status pill.
   - Visible `:focus-visible` ring in the accent.
8. **Copy rules.**
   - Sentence case, short.
   - Never blame the user; count what happened, not what didn't.
   - Use the companion voice (Fraunces italic, accent) only for text the AI actually generated or a canned companion line, never for system messages.
   - Use the sample content from the brief, not lorem ipsum.
9. **Don't reinvent components.** Panels, chips, stepper, moon scale, today's path, status pill, suggestion card, sheet, toast and empty state are the kit. If a screen seems to need something new, compose these first, then propose an addition in `design-system.md` before building it.
10. **Before shipping a screen,** check it against §7's don't list, run it at 360px and at 200% font scale, toggle reduced motion, and view it in dark mode at low brightness.
