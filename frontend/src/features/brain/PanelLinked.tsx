/**
 * Linked · n in the graph's panel (SCREENS §4.8 item 5, as in the canvas mockup): one row
 * per linked node, in type order (paper, note, topic, journal…), 52–56 px each, its type in
 * a caption. A tap selects that node. Journal rows quote their first line in Fraunces.
 * Unlinking and "Link to…" stay on the note page (P2-14).
 */

import { NodeShape } from "../../components/NodeShape";
import type { SyncRow } from "../../lib/db";
import { type LinkedGroup, typeWord } from "../../lib/notes";

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

function firstLine(text: unknown): string {
  return String(text ?? "").split("\n").find((l) => l.trim())?.trim() ?? "";
}

/** "Paper · arXiv · 2026", "Journal · 14 Oct", "Note". */
function rowCaption(node: SyncRow): string {
  if (node.type === "journal_entry") return `Journal · ${day.format(new Date(node.created_at))}`;
  if (node.type !== "source") return typeWord(node.type);
  const meta = (node.metadata ?? {}) as Record<string, unknown>;
  return ["Paper", meta.site, meta.year].filter((p) => p !== undefined && p !== null && p !== "").join(" · ");
}

export function PanelLinked({ groups, onSelect }: { groups: LinkedGroup[]; onSelect: (id: string) => void }) {
  const rows = groups.flatMap((g) => g.rows);
  return (
    <section aria-labelledby="graph-linked" className="mt-6">
      <h3 id="graph-linked" className="type-caption mb-1 font-semibold text-ink">
        Linked · {rows.length}
      </h3>
      {rows.length === 0 ? (
        <p className="type-body-s text-ink-muted">Nothing linked yet.</p>
      ) : (
        <ul aria-label="Linked" className="border-t border-line">
          {rows.map(({ edgeId, other }) => {
            const quote = other.type === "journal_entry" ? firstLine(other.body) : "";
            return (
              <li key={edgeId} className="border-b border-line">
                <button
                  type="button"
                  className="flex min-h-[54px] w-full items-center gap-3 py-2 text-left"
                  onClick={() => onSelect(other.id)}
                >
                  <NodeShape type={String(other.type)} size={18} className="text-ink" />
                  <span className="min-w-0 flex-1">
                    {quote ? (
                      <span className="type-journal block truncate text-[1rem] leading-snug">“{quote}”</span>
                    ) : (
                      <span className="type-body block break-words leading-snug">{String(other.title)}</span>
                    )}
                    <span className="type-caption block">{rowCaption(other)}</span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
