import { Link, type LinkProps } from "@tanstack/react-router";
import type { ReactNode } from "react";

import { Icon } from "./icons";

interface ListRowProps {
  title: ReactNode;
  /** Muted line under the title, e.g. "Coming in a later phase". */
  meta?: ReactNode;
  /** Right-hand value or caption. */
  trailing?: ReactNode;
  /** When set, the row is a link with a chevron. */
  to?: LinkProps["to"];
  /** The route's params, e.g. { goalId } for "/goals/$goalId". */
  params?: LinkProps["params"];
}

/**
 * A list row: at least 52 px, title in type-body, meta in type-caption, a hairline
 * between rows (decorative `--line`). Used for More, Settings and the Track overview.
 */
export function ListRow({ title, meta, trailing, to, params }: ListRowProps) {
  const body = (
    <>
      <span className="min-w-0 flex-1">
        <span className="type-body block">{title}</span>
        {meta && <span className="type-caption block">{meta}</span>}
      </span>
      {trailing && <span className="type-meta shrink-0">{trailing}</span>}
      {to && <Icon name="chevron" size={20} className="shrink-0 text-ink-muted" />}
    </>
  );
  const row = "flex min-h-[52px] w-full items-center gap-3 py-2 text-left";
  return (
    <li className="border-b border-line last:border-b-0">
      {to ? (
        <Link to={to} params={params} className={`${row} rounded-s`}>
          {body}
        </Link>
      ) : (
        <div className={row}>{body}</div>
      )}
    </li>
  );
}

export function List({ label, children }: { label?: string; children: ReactNode }) {
  return <ul aria-label={label}>{children}</ul>;
}
