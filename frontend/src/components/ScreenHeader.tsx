import { Link, type LinkProps } from "@tanstack/react-router";
import type { ReactNode } from "react";

import { Icon } from "./icons";
import { StatusPill } from "./StatusPill";

interface ScreenHeaderProps {
  title: string;
  /** Small line above the title, e.g. the date. */
  meta?: ReactNode;
  /** Right-hand actions, e.g. the capture "+" (P1-16). */
  actions?: ReactNode;
  /** A back link above the title, e.g. { to: "/more", label: "More" } (SCREENS §14.1). */
  back?: { to: LinkProps["to"]; label: string };
  /** Less room below, for screens where the content needs the height (the Brain graph). */
  compact?: boolean;
}

/**
 * A screen's title row with its status pill. The pill always has a place in the header,
 * under the title row on phones (DESIGN.md §5, SCREENS.md §4.7).
 */
export function ScreenHeader({ title, meta, actions, back, compact = false }: ScreenHeaderProps) {
  return (
    <header className={`${compact ? "pb-3" : "pb-6"} pt-[22px] lg:pt-10`}>
      {back && (
        <Link to={back.to} className="type-meta -ml-1 mb-2 inline-flex min-h-tap items-center gap-1 pr-2">
          <Icon name="chevron" size={18} className="rotate-180" />
          {back.label}
        </Link>
      )}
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
