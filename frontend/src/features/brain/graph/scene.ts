/**
 * What the Brain graph draws (P2-15, SCREENS §4.4–4.5): the local graph or the overview,
 * placed, as plain data for the canvas. Kept apart from the canvas so it can be tested
 * without WebGL.
 */

import type { SyncRow } from "../../../lib/db";
import type { LocalGraph } from "../../../lib/graph";
import { type Cluster, MORE_ID, type Overview, type Placed, type Role } from "../../../lib/graphLayout";
import { typeWord } from "../../../lib/notes";

export interface SceneNode {
  id: string;
  role: Role;
  x: number;
  y: number;
  size: number;
  type: string;
  title: string;
  /** What the label shows (a journal entry its date), or null for none. */
  text: string | null;
  /** After the text, kept when the text is cut short: a paper's "arXiv 2026". */
  suffix: string | null;
  order: number;
  /** For a suggested node: the suggestion's edge. */
  edgeId?: string;
}

export type EdgeKind = "kept" | "second" | "suggested";

export interface SceneEdge {
  id: string;
  source: string;
  target: string;
  kind: EdgeKind;
  /** The underlying edge row (a suggestion's, or the strongest link's). */
  edgeId: string;
}

export interface Scene {
  mode: "around" | "everything";
  centerId: string | null;
  nodes: SceneNode[];
  edges: SceneEdge[];
  clusters: Cluster[];
}

const pairKey = (a: string, b: string) => (a < b ? `${a}|${b}` : `${b}|${a}`);
const RANK: Record<EdgeKind, number> = { suggested: 0, kept: 1, second: 2 };

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

/** A label as the canvas mockup writes it: "Journal · 14 Oct", "Title · arXiv 2026". */
export function labelParts(node: SyncRow, desktop: boolean): { text: string; suffix: string | null } {
  if (node.type === "journal_entry") return { text: `Journal · ${day.format(new Date(node.created_at))}`, suffix: null };
  const title = String(node.title ?? "");
  if (node.type !== "source") return { text: title, suffix: null };
  const meta = (node.metadata ?? {}) as Record<string, unknown>;
  const parts = [meta.site, desktop ? meta.year : null].filter((p) => p !== undefined && p !== null && p !== "");
  return { text: title, suffix: parts.length ? parts.map(String).join(" ") : null };
}

function sceneNode(p: Placed, node: SyncRow | undefined, more: number, desktop: boolean): SceneNode {
  const parts = node ? labelParts(node, desktop) : { text: "", suffix: null };
  return {
    id: p.id,
    role: p.role,
    x: p.x,
    y: p.y,
    size: p.size,
    type: p.id === MORE_ID ? "more" : String(node?.type ?? "note"),
    title: p.id === MORE_ID ? `+${more} more` : String(node?.title ?? ""),
    text: !p.labelled ? null : p.id === MORE_ID ? `+${more} more` : parts.text,
    suffix: p.labelled ? parts.suffix : null,
    order: p.order,
  };
}

export function aroundScene(graph: LocalGraph, placed: Placed[], desktop = false): Scene {
  const byId = new Map<string, SyncRow>([graph.center, ...graph.first, ...graph.second].map((n) => [n.id, n]));
  const nodes = placed.map((p) => sceneNode(p, byId.get(p.id), graph.more, desktop));
  const center = graph.center.id;

  // One line per pair: a suggestion says the most, then a link to the centre.
  const edges = new Map<string, SceneEdge>();
  for (const edge of graph.edges) {
    const [source, target] = [String(edge.src), String(edge.dst)];
    const kind: EdgeKind =
      edge.status === "suggested" ? "suggested" : source === center || target === center ? "kept" : "second";
    const key = pairKey(source, target);
    const seen = edges.get(key);
    if (!seen || RANK[kind] < RANK[seen.kind]) edges.set(key, { id: key, source, target, kind, edgeId: edge.id });
  }
  for (const e of edges.values()) {
    if (e.kind !== "suggested") continue;
    const node = nodes.find((n) => n.id === (e.source === center ? e.target : e.source));
    if (node) node.edgeId = e.edgeId;
  }
  return { mode: "around", centerId: center, nodes, edges: [...edges.values()], clusters: [] };
}

export function overviewScene(nodes: SyncRow[], links: SyncRow[], overview: Overview, desktop = false): Scene {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const sceneNodes = overview.placed.map((p) => sceneNode(p, byId.get(p.id), 0, desktop));
  const edges = new Map<string, SceneEdge>();
  for (const edge of links) {
    const [source, target] = [String(edge.src), String(edge.dst)];
    if (!byId.has(source) || !byId.has(target) || source === target) continue;
    const key = pairKey(source, target);
    if (!edges.has(key)) edges.set(key, { id: key, source, target, kind: "second", edgeId: edge.id });
  }
  return { mode: "everything", centerId: null, nodes: sceneNodes, edges: [...edges.values()], clusters: overview.clusters };
}

/** "{Type}: {title}" (SCREENS §4.6), the node button's accessible name. */
export function nodeLabel(node: SceneNode): string {
  if (node.id === MORE_ID) return `${node.title.slice(1)} linked, not shown`;
  return `${typeWord(node.type)}: ${node.title}`;
}
