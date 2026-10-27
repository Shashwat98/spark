/**
 * The desktop graph's legend (SCREENS §4.10, as in the canvas mockup): the six node shapes
 * and the linked and suggested line samples, in two rows on a --surface panel at the
 * bottom left of the graph.
 */

import { NodeShape } from "../../components/NodeShape";

const SHAPES = [
  ["idea", "Idea"],
  ["note", "Note"],
  ["source", "Paper"],
  ["topic", "Topic"],
  ["goal", "Goal"],
  ["journal_entry", "Journal"],
] as const;

export function Legend({ className = "" }: { className?: string }) {
  return (
    <aside aria-label="Legend" className={`rounded-l bg-surface px-4 py-3 ${className}`}>
      <ul className="grid grid-cols-4 gap-x-5 gap-y-1.5">
        {SHAPES.map(([type, label]) => (
          <li key={type} className="type-caption flex items-center gap-1.5 text-ink">
            <NodeShape type={type} size={14} />
            {label}
          </li>
        ))}
        <li className="type-caption flex items-center gap-1.5 text-ink">
          <svg width="20" height="6" aria-hidden="true">
            <path d="M1 3h18" stroke="var(--ink)" strokeWidth="1.2" />
          </svg>
          Linked
        </li>
        <li className="type-caption flex items-center gap-1.5 text-ink">
          <svg width="20" height="6" aria-hidden="true">
            <path d="M1 3h18" stroke="var(--accent)" strokeWidth="1.5" strokeDasharray="4 3" />
          </svg>
          Suggested
        </li>
      </ul>
    </aside>
  );
}
