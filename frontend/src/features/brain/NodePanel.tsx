/**
 * The selected node (SCREENS §4.8), in the mobile sheet and the desktop right panel, as in
 * the canvas mockups: meta caption (with Open), title, the research form for ideas,
 * Suggested cards, and Linked · n, whose rows select their node. All of it reads the
 * device, so keeping and dismissing work offline.
 *
 * On a phone the sheet's Default snap shows the top suggestion (or the first linked rows),
 * so Suggested comes before the research form there; on desktop the order is SCREENS'.
 */

import { Link } from "@tanstack/react-router";
import { useMemo } from "react";

import { NodeShape } from "../../components/NodeShape";
import type { SyncRow } from "../../lib/db";
import { linkedGroups, metaCaption, suggestionsFor, typeWord } from "../../lib/notes";
import { ResearchFormPanel } from "../note/ResearchFormPanel";
import { SuggestionCard } from "../note/SuggestionCard";
import { PanelLinked } from "./PanelLinked";

interface NodePanelProps {
  node: SyncRow;
  nodes: SyncRow[];
  edges: SyncRow[];
  areaName: string | null;
  desktop: boolean;
  /** A suggestion tapped in the graph: its card goes first. */
  focusEdge?: string | null;
  onSelect: (id: string) => void;
}

export function NodePanel({ node, nodes, edges, areaName, desktop, focusEdge, onSelect }: NodePanelProps) {
  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const mine = useMemo(() => edges.filter((e) => e.src === node.id || e.dst === node.id), [edges, node.id]);
  const groups = linkedGroups(node.id, mine, byId);
  const suggested = suggestionsFor(node.id, mine, byId).sort(
    (a, b) => Number(b.edge.id === focusEdge) - Number(a.edge.id === focusEdge),
  );
  const count = groups.reduce((n, g) => n + g.rows.length, 0);
  const caption = desktop
    ? metaCaption(node, areaName)
    : [typeWord(node.type), areaName, `${count} ${count === 1 ? "link" : "links"}`].filter(Boolean).join(" · ");

  const suggestions = suggested.length > 0 && (
    <section aria-label={`Suggested · ${suggested.length}`} className="mt-4 space-y-2">
      {suggested.map((s) => (
        <SuggestionCard key={s.edge.id} suggestion={s} onTitle={onSelect} />
      ))}
    </section>
  );
  const form = node.type === "idea" && (
    <div className="mt-5">
      <ResearchFormPanel key={node.id} node={node} />
    </div>
  );

  return (
    <div>
      <div className="flex items-center justify-between gap-3">
        <p className="type-caption flex min-w-0 items-center gap-1.5">
          <NodeShape type={String(node.type)} size={14} className="shrink-0" />
          <span className="truncate">{caption}</span>
        </p>
        <Link
          to="/note/$noteId"
          params={{ noteId: node.id }}
          className="type-body-s -my-2 inline-flex min-h-tap shrink-0 items-center px-1 text-ink underline underline-offset-4"
        >
          Open
        </Link>
      </div>
      <h2 className={`mt-1 break-words ${desktop ? "type-heading text-[1.625rem]" : "type-heading text-[1.25rem]"}`}>
        {String(node.title)}
      </h2>
      {desktop ? (
        <>
          {form}
          {suggestions}
        </>
      ) : (
        <>
          {suggestions}
          {form}
        </>
      )}
      <PanelLinked groups={groups} onSelect={onSelect} />
    </div>
  );
}
