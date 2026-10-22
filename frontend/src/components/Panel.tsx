import type { HTMLAttributes } from "react";

/**
 * Panel (design-system.md §7; replaces "card"): translucent surface, 22 px radius,
 * 14 × 16 padding, no border, no shadow. Stack panels in one column, never in a grid
 * of identical tiles.
 */
export function Panel({ className = "", ...rest }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`rounded-l bg-surface px-4 py-3.5 ${className}`} {...rest} />;
}
