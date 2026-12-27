/** The six tabs (SCREENS.md §2.5; Calendar from P3-14, D-114) and which one a path belongs to. */

import type { IconName } from "./icons";

export interface Tab {
  to: "/" | "/calendar" | "/track" | "/brain" | "/journal" | "/more";
  label: string;
  icon: IconName;
  /** Other paths that belong to this tab (More holds Goals, Review, Settings). */
  owns?: string[];
}

export const TABS: readonly Tab[] = [
  { to: "/", label: "Today", icon: "today" },
  { to: "/calendar", label: "Calendar", icon: "calendar" },
  { to: "/track", label: "Track", icon: "track", owns: ["/history"] },
  { to: "/brain", label: "Brain", icon: "brain", owns: ["/note"] },
  { to: "/journal", label: "Journal", icon: "journal" },
  { to: "/more", label: "More", icon: "more", owns: ["/goals", "/review", "/settings", "/login"] },
];

export function activeTab(pathname: string): Tab["to"] {
  const match = TABS.find(
    (tab) =>
      (tab.to === "/" ? pathname === "/" : pathname === tab.to || pathname.startsWith(`${tab.to}/`)) ||
      tab.owns?.some((path) => pathname === path || pathname.startsWith(`${path}/`)),
  );
  return match?.to ?? "/";
}
