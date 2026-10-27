/**
 * The Brain's search (SCREENS §4.7): titles on the device, newest first while the field is
 * empty (it takes over from P2-14's "Recent"), and "Ask your notes" (P2-10) for what was
 * typed, the owner's choice for chat's home once the graph filled Brain (D-081).
 *
 * Mobile: an icon opens it full screen. Desktop: an inline field with the results below.
 * Choosing a result re-centres the graph on it.
 */

import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";

import { IconButton } from "../../components/Button";
import { TextField } from "../../components/Input";
import { NodeShape } from "../../components/NodeShape";
import type { SyncRow } from "../../lib/db";
import { typeWord } from "../../lib/notes";
import { timeAgo } from "../../lib/time";
import { AskNotes } from "./AskNotes";
import { searchTitles } from "./logic";

interface ResultsProps {
  nodes: SyncRow[];
  query: string;
  onChoose: (id: string) => void;
}

export function SearchResults({ nodes, query, onChoose }: ResultsProps) {
  const results = useMemo(() => searchTitles(nodes, query), [nodes, query]);
  const q = query.trim();
  // Asking is for what was typed when Ask was chosen; typing again goes back to titles.
  const [askedFor, setAskedFor] = useState<string | null>(null);
  const asking = askedFor === q;
  return (
    <div>
      <p className="type-caption mb-1">{q ? "In your brain" : "Recent"}</p>
      <ul aria-label={q ? "Matching notes" : "Recent notes"}>
        {results.map((node) => (
          <li key={node.id} className="border-b border-line last:border-b-0">
            <button
              type="button"
              className="flex min-h-[52px] w-full items-center gap-3 py-2 text-left"
              onClick={() => onChoose(node.id)}
            >
              <NodeShape type={String(node.type)} className="text-ink-muted" />
              <span className="min-w-0 flex-1">
                <span className="type-body block break-words">{String(node.title)}</span>
                <span className="type-caption block">
                  {typeWord(node.type)} · {timeAgo(node.created_at)}
                </span>
              </span>
            </button>
          </li>
        ))}
        {results.length === 0 && <li className="type-body-s py-3 text-ink-muted">No titles match that.</li>}
      </ul>
      <div className="mt-4">
        {asking ? (
          <AskNotes key={q} initialQuestion={q} autoAsk className="" />
        ) : (
          <button
            type="button"
            className="flex min-h-tap w-full items-center gap-2 rounded-l border border-dashed border-accent bg-accent-soft px-4 py-2 text-left"
            onClick={() => setAskedFor(q)}
          >
            <span className="type-companion text-[1rem]">{q ? `Ask your notes: “${q}”` : "Ask your notes…"}</span>
          </button>
        )}
      </div>
    </div>
  );
}

/** Mobile: full screen over the Brain tab (SCREENS §4.7). */
export function SearchScreen({
  nodes,
  onChoose,
  onClose,
}: {
  nodes: SyncRow[];
  onChoose: (id: string) => void;
  onClose: () => void;
}) {
  const [query, setQuery] = useState("");
  const field = useRef<HTMLInputElement>(null);
  useEffect(() => {
    field.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div role="dialog" aria-modal="true" aria-label="Search your brain" className="fixed inset-0 z-30 overflow-y-auto bg-paper">
      <div className="mx-auto max-w-[680px] px-gutter pb-10 pt-[22px]">
        <div className="flex items-end gap-2">
          <TextField
            ref={field}
            label="Search your brain"
            hideLabel
            className="min-w-0 flex-1"
            placeholder="Search ideas, notes, papers"
            autoComplete="off"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <IconButton icon="close" label="Close search" onClick={onClose} />
        </div>
        <div className="mt-5">
          <SearchResults nodes={nodes} query={query} onChoose={onChoose} />
        </div>
      </div>
    </div>
  );
}

/** Desktop: the toolbar's inline field, with results in a panel under it. */
export function SearchField({ nodes, onChoose }: { nodes: SyncRow[]; onChoose: (id: string) => void }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (e: PointerEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open]);
  return (
    <div
      ref={box}
      className="relative w-full min-w-[200px] max-w-[300px] flex-1"
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          setOpen(false);
          e.stopPropagation();
        }
      }}
    >
      <TextField
        label="Search your brain"
        hideLabel
        placeholder="Search ideas, notes, papers"
        autoComplete="off"
        value={query}
        onFocus={() => setOpen(true)}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
      />
      {open && (
        <Popover className="left-0 top-[calc(100%+8px)] w-[380px]">
          <SearchResults
            nodes={nodes}
            query={query}
            onChoose={(id) => {
              setOpen(false);
              setQuery("");
              onChoose(id);
            }}
          />
        </Popover>
      )}
    </div>
  );
}

/** A small floating panel (design-system.md §6: e1, solid surface). */
export function Popover({ className = "", children }: { className?: string; children: ReactNode }) {
  return (
    <div className={`absolute z-30 max-h-[70dvh] overflow-y-auto rounded-l bg-surface-solid p-4 shadow-e1 ${className}`}>
      {children}
    </div>
  );
}
