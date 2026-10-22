/**
 * Navigation (design-system.md §7, DESIGN.md §8). Phone and tablet: a bottom tab bar,
 * five equal columns, 62 high, icon 22 + type-tab; active is ink 600, inactive muted;
 * no highlight pill, no badges. Desktop (≥ 1024): a left rail, 88 wide, icon + label.
 */

import { Link, useRouterState } from "@tanstack/react-router";

import { Icon } from "./icons";
import { type Tab, TABS, activeTab } from "./tabs";

function TabLink({ tab, active, rail }: { tab: Tab; active: boolean; rail: boolean }) {
  return (
    <Link
      to={tab.to}
      aria-current={active ? "page" : undefined}
      className={
        "flex min-h-tap flex-col items-center justify-center gap-1 rounded-m " +
        (rail ? "w-full py-3 " : "h-full flex-1 ") +
        (active ? "text-ink" : "text-ink-muted")
      }
    >
      <Icon name={tab.icon} size={22} />
      <span className={`type-tab ${active ? "font-semibold" : ""}`}>{tab.label}</span>
    </Link>
  );
}

export function TabBar() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const current = activeTab(pathname);
  return (
    <nav aria-label="Main" className="flex h-[62px] items-stretch justify-around px-2 sm:px-10">
      {TABS.map((tab) => (
        <TabLink key={tab.to} tab={tab} active={tab.to === current} rail={false} />
      ))}
    </nav>
  );
}

export function Rail() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const current = activeTab(pathname);
  return (
    <nav aria-label="Main" className="flex w-[88px] flex-col items-stretch gap-1 px-2 pt-6">
      {TABS.map((tab) => (
        <TabLink key={tab.to} tab={tab} active={tab.to === current} rail />
      ))}
    </nav>
  );
}
