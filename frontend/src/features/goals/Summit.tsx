/**
 * Finishing a goal (SCREENS §10.4): the boulder at rest on the summit of the key frames' planet,
 * as a still line drawing. No figure, no motion, no confetti. Built from the loader's geometry
 * (the planet, its shrubs, the moon and orbit, the boulder's size), so it matches the key frames
 * (D-037); the view is cropped so the summit sits in the middle.
 */

import { BOULDER, MOON, ORBIT, PLANET, SHRUBS_PATH } from "../loader/geometry";

const SUMMIT = { x: PLANET.cx, y: PLANET.cy - PLANET.r }; // (290.7, 104.7)
const HALF = SUMMIT.x - (MOON.cx - 10); // wide enough to keep the moon in view
const VIEW = `${SUMMIT.x - HALF} 28 ${HALF * 2} 128`;

export function SummitDrawing({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox={VIEW}
      className={`block w-full text-ink ${className}`}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.4}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={ORBIT} className="text-ink-muted" stroke="currentColor" strokeWidth={0.9} strokeDasharray="2 5" />
      <circle cx={MOON.cx} cy={MOON.cy} r={MOON.r} strokeWidth={1.3} />
      <circle cx={PLANET.cx} cy={PLANET.cy} r={PLANET.r} />
      <path d={SHRUBS_PATH} strokeWidth={1.15} />
      <circle cx={SUMMIT.x} cy={SUMMIT.y - BOULDER.r} r={BOULDER.r} fill="var(--paper)" />
    </svg>
  );
}
