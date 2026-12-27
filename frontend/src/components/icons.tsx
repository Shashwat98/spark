/**
 * Icons (design-system.md §7): 24 grid, 1.5 stroke, round caps and joins, no fills,
 * currentColor — the same hand as the illustrations. Never a sparkle or wand for AI.
 * Paths beyond the documented set (check, close, chevron, minus) are drawn the same way.
 */

import type { SVGProps } from "react";

export type IconName =
  | "today"
  | "calendar"
  | "track"
  | "brain"
  | "journal"
  | "more"
  | "plus"
  | "minus"
  | "check"
  | "close"
  | "chevron"
  | "search";

const PATHS: Record<IconName, React.ReactNode> = {
  today: <path d="M3 17h18 M7 17a5 5 0 0 1 10 0 M12 4v3 M5.6 8.6l1.5 1.5 M18.4 8.6l-1.5 1.5" />,
  // Drawn in the same hand for the Calendar tab (P3-14, flagged in DESIGN_REVIEW).
  calendar: <path d="M6.5 5.5h11A2.5 2.5 0 0 1 20 8v9.5a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 17.5V8a2.5 2.5 0 0 1 2.5-2.5z M4 10.5h16 M8.5 3.5v4 M15.5 3.5v4" />,
  track: <path d="M5 19v-7 M12 19V5 M19 19v-10" />,
  brain: (
    <>
      <circle cx="6" cy="7" r="2.2" />
      <circle cx="18" cy="6" r="2.2" />
      <circle cx="12" cy="18" r="2.2" />
      <path d="M8.1 7.6l7.7-1.2 M7 9l4 7 M17 8.1l-4 7.8" />
    </>
  ),
  journal: (
    <path d="M5 5.5A1.5 1.5 0 0 1 6.5 4H18v14H6.5A1.5 1.5 0 0 0 5 19.5z M5 19.5A1.5 1.5 0 0 0 6.5 21H18 M9 8h5" />
  ),
  more: (
    <>
      <circle cx="5" cy="12" r="1.3" />
      <circle cx="12" cy="12" r="1.3" />
      <circle cx="19" cy="12" r="1.3" />
    </>
  ),
  plus: <path d="M12 5v14 M5 12h14" />,
  minus: <path d="M5 12h14" />,
  check: <path d="M5.5 12.5l4 4L18.5 7.5" />,
  close: <path d="M6.5 6.5l11 11 M17.5 6.5l-11 11" />,
  chevron: <path d="M9.5 6l6 6-6 6" />,
  search: (
    <>
      <circle cx="10.5" cy="10.5" r="6" />
      <path d="M15 15l5 5" />
    </>
  ),
};

interface IconProps extends Omit<SVGProps<SVGSVGElement>, "name"> {
  name: IconName;
  size?: number;
}

export function Icon({ name, size = 24, ...rest }: IconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...rest}
    >
      {PATHS[name]}
    </svg>
  );
}

/** The companion's mark: a small moon with a dotted orbit, in accent (design-system §7). */
export function CompanionMark({ size = 22 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="var(--accent)"
      strokeWidth={1.3}
      strokeLinecap="round"
      aria-hidden="true"
      focusable="false"
    >
      <circle cx="9" cy="14" r="5" />
      <path d="M3 9.5A11 11 0 0 1 21 7" strokeDasharray="1.5 3" />
      <circle cx="20" cy="6" r="1.6" />
    </svg>
  );
}
