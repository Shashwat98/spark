/**
 * The Sisyphus treadmill (D-017; frontend/src/assets/sisyphus/README.md, design-system §6).
 * He stays fixed mid-slope; the planet and its shrubs turn beneath him. Everything is a
 * pure function of one clock, so the planted foot moves at exactly ground speed.
 * The key frames are final (D-037): don't eyeball changes, recompute them.
 */

import planetLayer from "../../assets/sisyphus/sisyphus-layer-planet.svg?raw";

export const VIEWBOX = "0 0 340 270";
export const PLANET = { cx: 290.7, cy: 524.7, r: 420 } as const;
/** The figure's frame: rotated to mid-slope, origin on the ground, facing +x. */
export const FIGURE_TRANSFORM = "rotate(-22.9 290.7 524.7) translate(290.7 104.7)";

/** One planet revolution, seconds (right to left: −360°). */
export const PLANET_PERIOD_S = 90;
/** One stride, seconds. The far leg runs half a cycle behind (−1.365 s). */
export const STRIDE_S = 2.73;
/** The upper body bobs 0 → 1 px → 0 once per step (half a stride). */
export const BOB_PERIOD_S = STRIDE_S / 2;

/** The ground's speed under his feet: 2π · 420 / 90 ≈ 29.3 units/s. */
export const GROUND_SPEED = (2 * Math.PI * PLANET.r) / PLANET_PERIOD_S;

const HIP = "M12 -31";

/** Leg keyframes (figure-local, hip → knee → ankle → toe), from the README. 100% = 0%. */
export const LEG_KEYFRAMES: readonly (readonly [number, readonly number[]])[] = [
  [0.0, [31.9, -21.6, 26, 0.6, 32.5, 0.6]],
  [0.15, [28.9, -16.9, 14, 0.6, 20.5, 0.6]],
  [0.3, [21.7, -11.3, 2, 0.6, 8.5, 0.6]],
  [0.45, [10.9, -9, -10, 0.6, -3.5, 0.6]],
  [0.6, [-3.8, -15.7, -22, 0.6, -15.5, 2.8]], // toe-off
  [0.7, [7.6, -9.4, -15, -5.1, -8.5, -2.9]], // swing
  [0.8, [24.4, -12.8, 2, -7.4, 8.5, -5.2]],
  [0.9, [32.7, -23.5, 19, -5.1, 25.5, -2.9]],
  [1.0, [31.9, -21.6, 26, 0.6, 32.5, 0.6]],
];

const round = (n: number) => Math.round(n * 10) / 10;

/** Knee, ankle and toe at a point in the stride (phase in [0, 1)), linearly interpolated. */
export function legPoints(phase: number): number[] {
  const p = ((phase % 1) + 1) % 1;
  const i = LEG_KEYFRAMES.findIndex(([at], index) => p < (LEG_KEYFRAMES[index + 1]?.[0] ?? Infinity) && p >= at);
  const [fromAt, from] = LEG_KEYFRAMES[i]!;
  const [toAt, to] = LEG_KEYFRAMES[i + 1]!;
  const t = (p - fromAt) / (toAt - fromAt);
  return from.map((value, k) => value + (to[k]! - value) * t);
}

/** The `d` attribute for a leg at a point in the stride. */
export function legPath(phase: number): string {
  const [kx, ky, ax, ay, tx, ty] = legPoints(phase).map(round);
  return `${HIP} L${kx} ${ky} L${ax} ${ay} L${tx} ${ty}`;
}

export interface Pose {
  /** Degrees, about the planet's centre (0 → −360 over 90 s). */
  planetAngle: number;
  nearLeg: string;
  farLeg: string;
  /** Upper-body bob in px (0 → 1 → 0 each step, ease-in-out). */
  bob: number;
}

/** The whole scene at time `t` seconds. t = 0 is the reduced-motion still (frame 1). */
export function poseAt(t: number): Pose {
  const stride = t / STRIDE_S;
  return {
    planetAngle: -((t / PLANET_PERIOD_S) * 360) % 360,
    nearLeg: legPath(stride),
    farLeg: legPath(stride + 0.5),
    bob: (1 - Math.cos((2 * Math.PI * t) / BOB_PERIOD_S)) / 2,
  };
}

/** The shrubs, already placed around the planet in the asset; they turn with it. */
export const SHRUBS_PATH: string = (() => {
  const match = planetLayer.match(/id="shrubs"\s+d="([^"]+)"/);
  if (!match?.[1]) throw new Error("No shrubs path in sisyphus-layer-planet.svg");
  return match[1];
})();

export const BOULDER = { cx: 97.3, cy: -23.5, r: 34 } as const;
export const UPPER_BODY = {
  head: { cx: 50, cy: -57, r: 8 },
  torso: "M46 -50.5 L40 -46 L12 -31",
  armFar: "M39 -44 L51 -35 L64.5 -32.3",
  armNear: "M40 -46 L54 -40 L67.9 -40.5",
} as const;
export const MOON = { cx: 66.5, cy: 62.1, r: 5 } as const;
export const ORBIT = "M8 120 Q170 -70 336 62";
