/**
 * The note / idea page's logic (P2-14, SCREENS §6), kept apart from the components so it
 * can be tested: what's linked (and how), what's suggested, the meta caption, and the
 * `[[` autocomplete of edit mode. Everything reads rows from the device (Dexie), so the
 * page works offline.
 */

import type { SyncRow } from "./db";
import { isLiveSuggestion } from "./links";
import { normaliseTitle } from "./wikilinks";

export type NodeType =
  | "note" | "source" | "idea" | "topic" | "person"
  | "goal" | "milestone" | "target" | "journal_entry" | "review";  // prettier-ignore

/** How a type reads in captions and group headings (SCREENS §6.2, §4.8). */
export const TYPE_WORDS: Record<string, { one: string; many: string }> = {
  note: { one: "Note", many: "Notes" },
  idea: { one: "Idea", many: "Ideas" },
  source: { one: "Source", many: "Sources" },
  topic: { one: "Topic", many: "Topics" },
  person: { one: "Person", many: "People" },
  goal: { one: "Goal", many: "Goals" },
  milestone: { one: "Milestone", many: "Milestones" },
  target: { one: "Target", many: "Targets" },
  journal_entry: { one: "Journal", many: "Journal" },
  review: { one: "Review", many: "Reviews" },
};

/** The types a node can change between (D-072). */
export const CHANGEABLE_TYPES = ["note", "idea", "topic", "person"] as const;

/** Linked rows are grouped in this order (SCREENS §4.8: paper, note, topic, journal…). */
const GROUP_ORDER = ["source", "idea", "note", "topic", "person", "journal_entry", "goal", "milestone", "target", "review"];

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

export function typeWord(type: unknown): string {
  return TYPE_WORDS[String(type)]?.one ?? "Note";
}

/**
 * The body as read under its title. A capture's title is its first line (`deriveTitle`), so a
 * first line that only repeats the title is left out and the title doesn't show twice (P2-25).
 * Display only: Edit and the stored text keep it.
 */
export function bodyWithoutTitle(body: string, title: unknown): string {
  const lines = body.split("\n");
  const first = lines.findIndex((line) => line.trim());
  if (first < 0 || typeof title !== "string" || !title.trim()) return body;
  const line = lines[first]!.trim().replace(/^#+\s*/, "");
  if (normaliseTitle(line) !== normaliseTitle(title)) return body;
  const rest = lines.slice(first + 1);
  while (rest.length && !rest[0]!.trim()) rest.shift();
  return rest.join("\n");
}

/** "Idea · Learning · added 12 Oct" (SCREENS §6.2). */
export function metaCaption(node: SyncRow, areaName: string | null): string {
  const parts = [typeWord(node.type)];
  if (areaName) parts.push(areaName);
  parts.push(`added ${day.format(new Date(node.created_at))}`);
  return parts.join(" · ");
}

/** For a source: "arXiv · 2017 · Vaswani, Shazeer et al." */
export function sourceLine(node: SyncRow): string | null {
  const meta = (node.metadata ?? {}) as Record<string, unknown>;
  const authors = Array.isArray(meta.authors) ? (meta.authors as string[]) : [];
  const names = authors.length > 2 ? `${authors.slice(0, 2).join(", ")} et al.` : authors.join(", ");
  const parts = [meta.site, meta.year, names].filter((p) => p !== undefined && p !== null && p !== "");
  return parts.length ? parts.map(String).join(" · ") : null;
}

export interface LinkedRow {
  edgeId: string;
  other: SyncRow;
  /** "mentioned in the text" when this page's body links to it; "mentions this" for a backlink. */
  how: string | null;
  /** Hand-made and kept links can be unlinked here; mentions belong to the text. */
  canUnlink: boolean;
}

export interface LinkedGroup {
  type: string;
  heading: string;
  rows: LinkedRow[];
}

const visible = (node: SyncRow | undefined): node is SyncRow =>
  Boolean(node) && !node!.deleted_at && node!.status !== "suggested";

/** Everything linked to the node, both ways, grouped by type (SCREENS §6.2 item 7). */
export function linkedGroups(nodeId: string, edges: SyncRow[], nodes: Map<string, SyncRow>): LinkedGroup[] {
  const rows = new Map<string, LinkedRow>();
  for (const edge of edges) {
    if (edge.deleted_at || !["manual", "kept"].includes(String(edge.status))) continue;
    const outgoing = edge.src === nodeId;
    if (!outgoing && edge.dst !== nodeId) continue;
    const other = nodes.get(String(outgoing ? edge.dst : edge.src));
    if (!visible(other)) continue;
    const mention = edge.type === "mentions";
    const row: LinkedRow = {
      edgeId: edge.id,
      other,
      how: mention ? (outgoing ? "mentioned in the text" : "mentions this") : null,
      canUnlink: !mention,
    };
    // One row per other node: a mention in this page's text says the most.
    const seen = rows.get(other.id);
    if (!seen || (row.how === "mentioned in the text" && seen.how !== row.how)) rows.set(other.id, row);
  }
  const groups = new Map<string, LinkedRow[]>();
  for (const row of rows.values()) {
    const type = String(row.other.type);
    groups.set(type, [...(groups.get(type) ?? []), row]);
  }
  return [...groups.entries()]
    .sort(([a], [b]) => GROUP_ORDER.indexOf(a) - GROUP_ORDER.indexOf(b))
    .map(([type, list]) => ({
      type,
      heading: TYPE_WORDS[type]?.many ?? "Linked",
      rows: list.sort((a, b) => String(a.other.title).localeCompare(String(b.other.title))),
    }));
}

export interface Suggestion {
  edge: SyncRow;
  other: SyncRow;
}

/**
 * Live suggested links touching the node, best first. Research matches (a radar paper not
 * yet in the brain, D-079) are left to the matches feed (P2-16): keeping one also brings
 * the paper in, which this page can't undo from a device.
 */
export function suggestionsFor(
  nodeId: string,
  edges: SyncRow[],
  nodes: Map<string, SyncRow>,
  now: Date = new Date(),
): Suggestion[] {
  return edges
    .filter((e) => (e.src === nodeId || e.dst === nodeId) && isLiveSuggestion(e, now))
    .map((edge) => ({ edge, other: nodes.get(String(edge.src === nodeId ? edge.dst : edge.src)) }))
    .filter((s): s is Suggestion => visible(s.other))
    .sort((a, b) => Number(b.edge.score ?? 0) - Number(a.edge.score ?? 0));
}

// ---------------------------------------------------------------- [[ autocomplete

export interface Completion {
  /** Where the typed title starts (just after `[[`). */
  start: number;
  query: string;
  matches: string[];
}

const MAX_MATCHES = 6;

/** While the caret is inside an unclosed `[[…`, the titles that match what's typed. */
export function completionAt(body: string, caret: number, titles: string[]): Completion | null {
  const before = body.slice(0, caret);
  const open = before.lastIndexOf("[[");
  if (open < 0) return null;
  const query = before.slice(open + 2);
  if (/[\]\n[|#]/.test(query)) return null;
  const key = normaliseTitle(query);
  const seen = new Set<string>();
  const ranked = titles
    .filter((t) => {
      const k = normaliseTitle(t);
      if (!k || seen.has(k) || !k.includes(key)) return false;
      seen.add(k);
      return true;
    })
    .sort((a, b) => {
      const pa = normaliseTitle(a).startsWith(key) ? 0 : 1;
      const pb = normaliseTitle(b).startsWith(key) ? 0 : 1;
      return pa - pb || a.localeCompare(b);
    });
  return { start: open + 2, query, matches: ranked.slice(0, MAX_MATCHES) };
}

/** Put the chosen title in, closing the link; returns the new body and caret. */
export function insertCompletion(
  body: string,
  completion: Completion,
  caret: number,
  title: string,
): { body: string; caret: number } {
  const after = body.slice(caret);
  const closes = after.startsWith("]]");
  const next = `${body.slice(0, completion.start)}${title}]]${closes ? after.slice(2) : after}`;
  return { body: next, caret: completion.start + title.length + 2 };
}

/**
 * Normalised title → the node a `[[link]]` to it opens: the oldest live node with that
 * title, never the page itself or an unkept radar paper (the rule of D-072, as in
 * `resolveTitles`, here over rows already read).
 */
export function titleMap(nodes: SyncRow[], exclude: string): Map<string, string> {
  const map = new Map<string, string>();
  const sorted = nodes
    .filter((n) => visible(n) && n.id !== exclude)
    .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at) || a.id.localeCompare(b.id));
  for (const node of sorted) {
    const key = normaliseTitle(String(node.title ?? ""));
    if (key && !map.has(key)) map.set(key, node.id);
  }
  return map;
}
