/**
 * Empty-state line drawings in the planet vocabulary (DESIGN.md §1, design-system.md §6):
 * a planet arc with a sapling, a pebble, a moon on a dotted orbit. Single 1.4 strokes,
 * round caps, no fills, currentColor; the shapes are the loader's own shrub paths.
 */

const SAPLING = "M0 0 L0 -14 M0 -6 L-5 -11 M0 -9 L5 -14 M0 -12 L-3 -16";
const PEBBLE = "M-4 0 Q-3 -3 0 -3 Q3 -3 4 0";
const TUFT = "M-4 0 L-6 -5 M0 0 L0 -7 M4 0 L6 -5";

// A point on the arc `M10 128 Q150 88 290 128` and the slope there, for planting shapes.
function onArc(t: number): { x: number; y: number; angle: number } {
  const [x0, y0, cx, cy, x1, y1] = [10, 128, 150, 88, 290, 128];
  const x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1;
  const y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1;
  const dx = 2 * (1 - t) * (cx - x0) + 2 * t * (x1 - cx);
  const dy = 2 * (1 - t) * (cy - y0) + 2 * t * (y1 - cy);
  return { x, y, angle: (Math.atan2(dy, dx) * 180) / Math.PI };
}

function Planted({ d, t, scale = 1.6 }: { d: string; t: number; scale?: number }) {
  const { x, y, angle } = onArc(t);
  return <path d={d} transform={`translate(${x} ${y}) rotate(${angle}) scale(${scale})`} />;
}

export type IllustrationName = "sapling" | "pebble-and-sapling" | "tuft-and-moon";

/** 300 × 150 drawing, as in SCREENS.md §7.1. */
export function Illustration({ name, className }: { name: IllustrationName; className?: string }) {
  return (
    <svg
      viewBox="0 0 300 150"
      width="300"
      height="150"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.4}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M10 128 Q150 88 290 128" />
      {name === "sapling" && (
        <>
          <Planted d={SAPLING} t={0.5} scale={2} />
          <circle cx="232" cy="38" r="7" />
          <path d="M36 70 Q150 -6 272 30" strokeDasharray="2 5" stroke="var(--ink-muted)" strokeWidth={0.9} />
        </>
      )}
      {name === "pebble-and-sapling" && (
        <>
          <Planted d={PEBBLE} t={0.36} scale={2.2} />
          <Planted d={SAPLING} t={0.58} scale={2} />
        </>
      )}
      {name === "tuft-and-moon" && (
        <>
          <Planted d={TUFT} t={0.44} scale={2} />
          <Planted d={PEBBLE} t={0.62} scale={1.8} />
          <circle cx="226" cy="40" r="6" />
          <path d="M60 64 Q150 4 262 34" strokeDasharray="2 5" stroke="var(--ink-muted)" strokeWidth={0.9} />
        </>
      )}
    </svg>
  );
}
