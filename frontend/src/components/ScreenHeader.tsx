import type { ReactNode } from "react";

import { StatusPill } from "./StatusPill";

interface ScreenHeaderProps {
  title: string;
  /** Small line above the title, e.g. the date. */
  meta?: ReactNode;
  /** Right-hand actions, e.g. the capture "+" (P1-16). */
  actions?: ReactNode;
}

/**
 * A screen's title row with its status pill. The pill always has a place in the header,
 * under the title row on phones (DESIGN.md §5, SCREENS.md §4.7).
 */
export function ScreenHeader({ title, meta, actions }: ScreenHeaderProps) {
  return (
    <header className="pb-6 pt-[22px] lg:pt-10">
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          {meta && <p className="type-meta">{meta}</p>}
          <h1 className="type-display">{title}</h1>
        </div>
        {actions}
      </div>
      <StatusPill className="mt-3" />
    </header>
  );
}
