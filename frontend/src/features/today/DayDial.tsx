/**
 * The day dial (design-system.md §7; D-033): a 24-hour ring, midnight at the bottom and
 * noon at the top, ticks at 00/06/12/18, and "now" as the accent dot. Phase 1 draws only
 * the ring and "now"; the sleep and duration arcs come with the metrics that feed them.
 * 128 px, 112 below 375 px wide, 160 on desktop (DESIGN.md §8).
 */

import { DIAL_RADIUS as R, dialPoint } from "./helpers";

const C = 80;
const clock = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });

export function DayDial({ now }: { now: Date }) {
  const hours = now.getHours() + now.getMinutes() / 60;
  const dot = dialPoint(hours);
  const time = clock.format(now);
  return (
    <svg
      viewBox="0 0 160 160"
      role="img"
      aria-label={`Day dial. Now ${time}`}
      className="size-[112px] shrink-0 min-[375px]:size-32 lg:size-40"
    >
      <circle cx={C} cy={C} r={R} fill="none" stroke="var(--line)" strokeWidth={1} />
      {[0, 6, 12, 18].map((h) => {
        const outer = dialPoint(h, R);
        const inner = dialPoint(h, R - 6);
        return (
          <line
            key={h}
            x1={inner.x}
            y1={inner.y}
            x2={outer.x}
            y2={outer.y}
            stroke="var(--ink-muted)"
            strokeWidth={1}
            strokeLinecap="round"
          />
        );
      })}
      <circle cx={dot.x} cy={dot.y} r={4.5} fill="var(--accent)" />
      <text
        x={C}
        y={C + 4}
        textAnchor="middle"
        fill="var(--ink)"
        className="font-display tabular-nums [font-variation-settings:'SOFT'_100]"
        fontSize={22}
      >
        {time}
      </text>
      <text
        x={C}
        y={C + 20}
        textAnchor="middle"
        fill="var(--ink-muted)"
        className="font-ui"
        fontSize={9}
        letterSpacing={1}
      >
        NOW
      </text>
    </svg>
  );
}
