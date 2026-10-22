import { useEffect, useRef } from "react";

import {
  BOULDER,
  FIGURE_TRANSFORM,
  MOON,
  ORBIT,
  PLANET,
  SHRUBS_PATH,
  UPPER_BODY,
  VIEWBOX,
  poseAt,
} from "./geometry";

/**
 * The loader drawing (design-system.md §6), inline so it themes with `--ink` and needs no
 * request offline. One requestAnimationFrame loop drives the planet, both legs and the
 * bob from the same clock (no CSS path animation; Safari is unreliable with it). With
 * `still`, it's frame 1: the reduced-motion version.
 */
export function SisyphusScene({ still = false, className = "" }: { still?: boolean; className?: string }) {
  const planet = useRef<SVGGElement>(null);
  const nearLeg = useRef<SVGPathElement>(null);
  const farLeg = useRef<SVGPathElement>(null);
  const upperBody = useRef<SVGGElement>(null);
  const first = poseAt(0);

  useEffect(() => {
    if (still) return;
    let frame = 0;
    const start = performance.now();
    const draw = (now: number) => {
      const pose = poseAt((now - start) / 1000);
      planet.current?.setAttribute("transform", `rotate(${pose.planetAngle} ${PLANET.cx} ${PLANET.cy})`);
      nearLeg.current?.setAttribute("d", pose.nearLeg);
      farLeg.current?.setAttribute("d", pose.farLeg);
      upperBody.current?.setAttribute("transform", `translate(0 ${pose.bob.toFixed(3)})`);
      frame = requestAnimationFrame(draw);
    };
    frame = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(frame);
  }, [still]);

  return (
    <svg
      viewBox={VIEWBOX}
      className={`overflow-visible text-ink ${className}`}
      preserveAspectRatio="xMidYMax meet"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.4}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d={ORBIT} stroke="var(--ink-muted)" strokeWidth={0.9} strokeDasharray="2 5" />
      <circle cx={MOON.cx} cy={MOON.cy} r={MOON.r} strokeWidth={1.3} />
      <g ref={planet} transform={`rotate(0 ${PLANET.cx} ${PLANET.cy})`}>
        <circle cx={PLANET.cx} cy={PLANET.cy} r={PLANET.r} />
        <path d={SHRUBS_PATH} strokeWidth={1.15} />
      </g>
      <g transform={FIGURE_TRANSFORM}>
        {/* The one permitted fill: the boulder is paper, so shrubs pass behind it. */}
        <circle cx={BOULDER.cx} cy={BOULDER.cy} r={BOULDER.r} fill="var(--paper)" fillOpacity={0.92} />
        <path ref={farLeg} d={first.farLeg} />
        <path ref={nearLeg} d={first.nearLeg} />
        <g ref={upperBody} transform="translate(0 0)">
          <path d={UPPER_BODY.torso} />
          <path d={UPPER_BODY.armFar} />
          <path d={UPPER_BODY.armNear} />
          <circle cx={UPPER_BODY.head.cx} cy={UPPER_BODY.head.cy} r={UPPER_BODY.head.r} />
        </g>
      </g>
    </svg>
  );
}
