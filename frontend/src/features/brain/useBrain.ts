/**
 * The Brain graph's data (P2-15): everything comes from the device (Dexie), so the graph
 * renders offline with no spinner, and keep / dismiss show at once (SCREENS §4.9).
 */

import { useLiveQuery } from "dexie-react-hooks";
import { useMemo } from "react";

import { type SyncRow, getDB } from "../../lib/db";
import {
  GRAPH_TYPES,
  type GraphFilters,
  type LocalGraph,
  allows,
  defaultCenter,
  edgesByNode,
  isLiveNode,
  isVisibleEdge,
  localGraph,
} from "../../lib/graph";
import { DESKTOP, MOBILE, communities, overviewLayout, radialLayout } from "../../lib/graphLayout";
import { type Scene, aroundScene, overviewScene } from "./graph/scene";

export interface BrainRows {
  nodes: SyncRow[];
  edges: SyncRow[];
  areas: SyncRow[];
}

export function useBrainRows(): BrainRows | undefined {
  return useLiveQuery(async () => {
    const db = getDB();
    const [nodes, edges, areas] = await Promise.all([db.nodes.toArray(), db.edges.toArray(), db.areas.toArray()]);
    return { nodes, edges, areas };
  }, []);
}

/** The nodes the brain shows: live, not a research match waiting in the feed, of a brain type. */
export function brainNodes(nodes: SyncRow[]): SyncRow[] {
  return nodes.filter((n) => isLiveNode(n) && n.status !== "suggested" && GRAPH_TYPES.has(String(n.type)));
}

export interface BrainView {
  /** The node in the middle, after falling back from a missing or deleted one. */
  centerId: string | null;
  graph: LocalGraph | null;
  scene: Scene | null;
}

export function buildAround(
  rows: BrainRows,
  wanted: string | null,
  filters: GraphFilters,
  options: { desktop: boolean; expanded: boolean; now?: Date },
): BrainView {
  const nodes = new Map(rows.nodes.map((n) => [n.id, n]));
  const wantedNode = wanted ? nodes.get(wanted) : undefined;
  const centerId = wantedNode && brainNodes([wantedNode]).length ? wanted : defaultCenter(rows.nodes);
  if (!centerId) return { centerId: null, graph: null, scene: null };
  const graph = localGraph(centerId, nodes, edgesByNode(rows.edges), {
    hops: 2,
    filters,
    expanded: options.expanded,
    now: options.now,
  });
  if (!graph) return { centerId: null, graph: null, scene: null };
  const placed = radialLayout(graph, options.desktop ? DESKTOP : MOBILE);
  return { centerId, graph, scene: aroundScene(graph, placed, options.desktop) };
}

export function buildEverything(rows: BrainRows, filters: GraphFilters, desktop = false, now: Date = new Date()): Scene {
  const nodes = brainNodes(rows.nodes).filter((n) => allows(filters, n));
  const ids = new Set(nodes.map((n) => n.id));
  const links = rows.edges.filter(
    (e) =>
      isVisibleEdge(e, now) &&
      e.status !== "suggested" &&
      ids.has(String(e.src)) &&
      ids.has(String(e.dst)),
  );
  const pairs = links.map((e) => [String(e.src), String(e.dst)] as [string, string]);
  const groups = communities([...ids], pairs);
  return overviewScene(nodes, links, overviewLayout(nodes, pairs, groups), desktop);
}

export function useAround(
  rows: BrainRows | undefined,
  wanted: string | null,
  filters: GraphFilters,
  desktop: boolean,
  expanded: boolean,
): BrainView {
  return useMemo(
    () => (rows ? buildAround(rows, wanted, filters, { desktop, expanded }) : { centerId: null, graph: null, scene: null }),
    [rows, wanted, filters, desktop, expanded],
  );
}

export function useEverything(
  rows: BrainRows | undefined,
  filters: GraphFilters,
  on: boolean,
  desktop: boolean,
): Scene | null {
  return useMemo(() => (rows && on ? buildEverything(rows, filters, desktop) : null), [rows, filters, on, desktop]);
}
