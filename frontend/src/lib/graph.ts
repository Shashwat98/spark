/**
 * The local graph around one node, from the device's rows (P2-15, SCREENS §4.2, D-066).
 * The twin of the laptop's `services/graph.py` (D-072), so the Brain graph draws from
 * Dexie and keep / dismiss work offline (SCREENS §4.9). Both are tested on the shared
 * `graph.cases.json`.
 *
 * - Live suggestions come first: up to 3, best score first (they take the 12 o'clock
 *   slots); any further suggestions queue after the linked neighbours.
 * - Then linked neighbours: kept links before other links, each most recent first.
 * - 2-hop nodes are reached through the labelled 1-hop nodes by linked edges only, most
 *   recent first.
 * - Hidden: deleted and archived nodes, dismissed and expired suggestions, and radar papers
 *   (suggested nodes). The laptop shows a radar paper as a suggestion for its idea; the
 *   device leaves research matches to the feed (P2-16, as the note page does, D-080) unless
 *   `matches` is set.
 * - Filters (types, areas, created since) apply to 1-hop and 2-hop nodes; the centre always
 *   shows.
 */

import type { SyncRow } from "./db";

export const LABELLED_CAP = 12;
export const SUGGESTED_CAP = 3;
export const SECOND_HOP_CAP = 16;
/** The "+n more" cluster opened: the ring takes more, within ~40 elements (SCREENS §4.9). */
export const EXPANDED_CAP = 24;
export const MAX_ELEMENTS = 40;
const LINKED = new Set(["manual", "kept"]);

export interface GraphFilters {
  types?: ReadonlySet<string> | null;
  areas?: ReadonlySet<string> | null;
  since?: Date | null;
}

export interface GraphOptions {
  hops?: 1 | 2;
  filters?: GraphFilters;
  now?: Date;
  /** The "+n more" cluster is open: up to EXPANDED_CAP labelled nodes. */
  expanded?: boolean;
  /** Show radar papers as suggestions, as the laptop does (off on the device). */
  matches?: boolean;
}

export interface LocalGraph {
  center: SyncRow;
  /** Labelled 1-hop nodes, in display order. */
  first: SyncRow[];
  /** Which of `first` are suggestions. */
  suggested: Set<string>;
  /** 1-hop neighbours beyond the cap ("+n more"). */
  more: number;
  second: SyncRow[];
  /** 2-hop id → the 1-hop ids it's reached through. */
  via: Map<string, string[]>;
  /** Every edge between shown nodes. */
  edges: SyncRow[];
}

const time = (value: unknown): number => (value ? Date.parse(String(value)) : 0);

export function allows(filters: GraphFilters, node: SyncRow): boolean {
  if (filters.types?.size && !filters.types.has(String(node.type))) return false;
  if (filters.areas?.size && !filters.areas.has(String(node.area_id ?? ""))) return false;
  return !filters.since || time(node.created_at) >= filters.since.getTime();
}

export function isLiveNode(node: SyncRow | undefined): node is SyncRow {
  return Boolean(node) && !node!.deleted_at && node!.status !== "archived" && !isDraftGoal(node!);
}

/** A goal still being talked through isn't in the graph yet (P3-04, D-102). */
export function isDraftGoal(node: SyncRow): boolean {
  return node.type === "goal" && Boolean((node.metadata as Record<string, unknown> | null | undefined)?.draft);
}

/** Not deleted, not dismissed, and a suggestion only until it fades (D-077). */
export function isVisibleEdge(edge: SyncRow, now: Date): boolean {
  if (edge.deleted_at || edge.status === "dismissed") return false;
  return edge.status !== "suggested" || !edge.expires_at || time(edge.expires_at) > now.getTime();
}

const other = (edge: SyncRow, id: string): string => String(edge.src === id ? edge.dst : edge.src);

/** Newest first, as the laptop orders them; ties by id so every device agrees. */
const newestFirst = (a: SyncRow, b: SyncRow): number =>
  time(b.updated_at) - time(a.updated_at) || a.id.localeCompare(b.id);

/** The edges by node, for repeated look-ups over the device's rows. */
export function edgesByNode(edges: Iterable<SyncRow>): Map<string, SyncRow[]> {
  const index = new Map<string, SyncRow[]>();
  for (const edge of edges) {
    for (const end of [String(edge.src), String(edge.dst)]) {
      const list = index.get(end);
      if (list) list.push(edge);
      else index.set(end, [edge]);
    }
  }
  return index;
}

function touching(index: Map<string, SyncRow[]>, ids: Iterable<string>, now: Date): SyncRow[] {
  const seen = new Map<string, SyncRow>();
  for (const id of ids) for (const edge of index.get(id) ?? []) seen.set(edge.id, edge);
  return [...seen.values()].filter((e) => isVisibleEdge(e, now)).sort(newestFirst);
}

export function localGraph(
  centerId: string,
  nodes: Map<string, SyncRow>,
  index: Map<string, SyncRow[]>,
  options: GraphOptions = {},
): LocalGraph | null {
  const { hops = 1, filters = {}, now = new Date(), expanded = false, matches = false } = options;
  const center = nodes.get(centerId);
  if (!isLiveNode(center)) return null;
  const live = (id: string) => {
    const node = nodes.get(id);
    // A plan's targets are its tasks and metric targets, shown on Today and Track; around a
    // goal the graph shows its milestones (P3-07).
    return isLiveNode(node) && node.type !== "target" ? node : undefined;
  };

  // One entry per neighbour: its most important edge decides its place.
  const suggestions = new Map<string, SyncRow>();
  const linked = new Map<string, SyncRow>();
  for (const edge of touching(index, [centerId], now)) {
    const id = other(edge, centerId);
    const node = live(id);
    if (!node || !allows(filters, node)) continue;
    if (edge.status === "suggested") {
      if (node.status === "suggested" && !matches) continue; // a research match: the feed's
      if (!suggestions.has(id)) suggestions.set(id, edge);
    } else if (node.status !== "suggested" && !linked.has(id)) {
      linked.set(id, edge); // an unkept paper shows only as a suggestion
    }
  }
  for (const id of linked.keys()) suggestions.delete(id); // already linked: nothing to add

  const byScore = [...suggestions.keys()].sort(
    (a, b) => Number(suggestions.get(b)!.score ?? 0) - Number(suggestions.get(a)!.score ?? 0),
  );
  const ranked = [...linked.entries()]
    .sort(([, a], [, b]) => Number(a.status !== "kept") - Number(b.status !== "kept") || time(b.updated_at) - time(a.updated_at))
    .map(([id]) => id);
  // The best suggestions first, then linked neighbours, then any further suggestions.
  const order = [...byScore.slice(0, SUGGESTED_CAP), ...ranked, ...byScore.slice(SUGGESTED_CAP)];
  const cap = expanded ? EXPANDED_CAP : LABELLED_CAP;
  const first = order.slice(0, cap).map((id) => nodes.get(id)!);
  const graph: LocalGraph = {
    center,
    first,
    more: order.length - first.length,
    suggested: new Set(first.map((n) => n.id).filter((id) => suggestions.has(id))),
    second: [],
    via: new Map(),
    edges: [],
  };
  const shown = new Set([centerId, ...first.map((n) => n.id)]);

  if (hops >= 2 && first.length) {
    const secondCap = Math.min(SECOND_HOP_CAP, MAX_ELEMENTS - shown.size - (graph.more ? 1 : 0));
    const firsts = new Set(first.map((n) => n.id).filter((id) => !graph.suggested.has(id)));
    const beyond = touching(index, firsts, now).filter((e) => LINKED.has(String(e.status)) || e.type === "mentions");
    for (const edge of beyond) {
      for (const one of [String(edge.src), String(edge.dst)]) {
        const id = other(edge, one);
        const node = live(id);
        if (!firsts.has(one) || !node || shown.has(id)) continue;
        if (node.status === "suggested" || !allows(filters, node)) continue;
        let through = graph.via.get(id);
        if (!through) {
          if (graph.second.length >= secondCap) continue;
          graph.second.push(node);
          graph.via.set(id, (through = []));
        }
        if (!through.includes(one)) through.push(one);
      }
    }
    for (const node of graph.second) shown.add(node.id);
  }

  graph.edges = touching(index, shown, now).filter(
    (e) => shown.has(String(e.src)) && shown.has(String(e.dst)) && keeps(e, graph),
  );
  return graph;
}

/** Suggested edges show only between the centre and its suggestions. */
function keeps(edge: SyncRow, graph: LocalGraph): boolean {
  if (edge.status !== "suggested") return true;
  const ends = [String(edge.src), String(edge.dst)];
  return ends.includes(graph.center.id) && ends.some((id) => graph.suggested.has(id));
}

/** The node the graph opens on first: the newest idea, else the newest node (SCREENS §4.2). */
export function defaultCenter(nodes: Iterable<SyncRow>): string | null {
  let idea: SyncRow | null = null;
  let any: SyncRow | null = null;
  for (const node of nodes) {
    if (!isLiveNode(node) || node.status === "suggested" || !GRAPH_TYPES.has(String(node.type))) continue;
    const newer = (best: SyncRow | null) => !best || time(node.created_at) > time(best.created_at);
    if (node.type === "idea" && newer(idea)) idea = node;
    if (newer(any)) any = node;
  }
  return (idea ?? any)?.id ?? null;
}

/** The types that live in the brain: a goal comes with its milestones once its plan starts (P3-07);
 * reviews and a plan's targets stay out. */
export const GRAPH_TYPES = new Set(["idea", "note", "source", "topic", "person", "goal", "milestone", "journal_entry"]);
