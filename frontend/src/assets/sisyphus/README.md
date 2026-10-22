# Sisyphus treadmill: Spark loader key frames

The loader is a treadmill. Sisyphus stays fixed mid-slope, leaning into the boulder and stepping in place. The planet, with its shrubs, turns right to left beneath him, so it reads as climbing. He never arrives.

## Files

| File | What it is |
|---|---|
| `sisyphus-frame-1-contact.svg` | t = 0 ms: near foot planted forward, far foot passing under the hip |
| `sisyphus-frame-2-drive.svg` | t = 683 ms: near leg driving back, far leg swinging through, shoulders dipped 1px |
| `sisyphus-frame-3-switch.svg` | t = 1365 ms: feet swapped, far foot planted, near foot passing |
| `sisyphus-frame-4-recover.svg` | t = 2048 ms: far leg driving back, near leg swinging, shoulders dipped 1px |
| `sisyphus-layer-figure.svg` | Build layer: figure and boulder only (frame 1 legs). Stays fixed |
| `sisyphus-layer-planet.svg` | Build layer: moon, orbit, planet and shrubs. This is what rotates |

Each frame shows the planet rotated to match its time (0°, −2.73°, −5.46°, −8.19°), so the shrubs visibly advance from frame to frame. Frame 1 doubles as the reduced-motion still.

The two legs are drawn identically, so frames 1 and 3 (and 2 and 4) share a silhouette, with the near and far legs swapped. That is expected for a two-legged stride.

## How to animate it (see `design-system.md` §6)

1. **Planet layer:** rotate `#planet-layer` from 0 to −360° over **90 s**, linear, about `(290.7, 524.7)`.
2. **Legs:** cycle **T = 2.73 s**, linear. `#leg-near` runs the keyframes below from phase 0, `#leg-far` runs the same keyframes offset by half a cycle (−1.365 s). Interpolate the 4 points linearly in JS (`requestAnimationFrame`) and write the `d` attribute. Don't rely on CSS `d: path()`, which Safari doesn't support reliably.
3. **Upper body:** `#upper-body` translates `0 → 1px → 0` every **1.365 s** (once per step), ease-in-out.
4. **Boulder:** a plain circle, so no visible roll. If you ever add a mark to it, rotate it +360° every 7.29 s about its centre.

The step length and timing are matched to the ground speed (2π·420 / 90 s ≈ 29.3 units/s), so the planted foot moves back at exactly the speed of the ground under it, with no foot-skate. If you change the planet speed, scale T by the same factor.

### Leg keyframes (figure-local; hip → knee → ankle → toe)

```
  0%  M12 -31 L31.9 -21.6 L26 0.6 L32.5 0.6
 15%  M12 -31 L28.9 -16.9 L14 0.6 L20.5 0.6
 30%  M12 -31 L21.7 -11.3 L2 0.6 L8.5 0.6
 45%  M12 -31 L10.9 -9 L-10 0.6 L-3.5 0.6
 60%  M12 -31 L-3.8 -15.7 L-22 0.6 L-15.5 2.8     toe-off
 70%  M12 -31 L7.6 -9.4 L-15 -5.1 L-8.5 -2.9      swing
 80%  M12 -31 L24.4 -12.8 L2 -7.4 L8.5 -5.2
 90%  M12 -31 L32.7 -23.5 L19 -5.1 L25.5 -2.9
100%  = 0%
```

## Scene conventions
- `viewBox="0 0 340 270"`, rendered full-width and bottom-anchored. Planet: centre `(290.7, 524.7)`, `r 420`; summit `(290.7, 104.7)`.
- Figure: `<g id="figure" transform="rotate(-22.9 290.7 524.7) translate(290.7 104.7)">`. In that local frame the ground passes through the origin and he faces +x.
- Part ids: `boulder`, `leg-far`, `leg-near`, `upper-body` (containing `torso`, `arm-far`, `arm-near`, `head`), `planet-layer` (containing `planet`, `shrubs`), `orbit`, `moon`.
- Draw order: sky, planet layer, then figure. The boulder is filled with paper so shrubs pass behind it.

## Style
- `stroke="currentColor"`, root `color="#2B1F12"` (light-theme ink). Inline the SVG and set `color: var(--ink)` to theme it.
- Stroke 1.4 (shrubs 1.15, orbit 0.9 dashed in muted ink), round caps and joins, no fills except the boulder's occlusion fill (`#EAD5AC` at 92%). Swap that to `var(--paper)` when inlined, or the boulder will look wrong in dark mode.

`tools/make_frames.py` regenerated every file from the keyframes above. It isn't in this repo; the key frames are final (D-037).
