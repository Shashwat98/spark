/**
 * Where the Brain graph puts things (P2-15, SCREENS §4.3, D-065). Pure functions, so the
 * same graph always looks the same, and tested.
 *
 * "Around this" is radial: the selected node at the centre; 1-hop nodes on a ring with
 * 6 o'clock left free for the centre's label, suggestions centred on 12 o'clock and the
 * rest by type (topic, paper, note, journal, goal, idea), clockwise from the slot left of
 * the suggestions, as in the canvas mockup; 2-hop nodes 60–90 px beyond their parent,
 * fanned within ±25°, or between their parents when they have two. Labels sit below their
 * nodes. A light collision nudge runs before first paint; nothing moves after it.
 *
 * "Everything" packs Louvain's communities as circles (D-065): members on a sunflower
 * spiral inside each, the biggest community first, the others placed outward.
 *
 * Coordinates are CSS pixels with y pointing down; (0, 0) is the selected node.
 */

import Graph from "graphology";
import louvain from "graphology-communities-louvain";

import type { SyncRow } from "./db";
import type { LocalGraph } from "./graph";

export const MORE_ID = "__more__";

export type Role = "center" | "first" | "suggested" | "second" | "more";

export interface Placed {
  id: string;
  role: Role;
  x: number;
  y: number;
  /** The shape's width in px (SCREENS §4.4). */
  size: number;
  /** Labelled nodes carry their label below them; 2-hop nodes have none. */
  labelled: boolean;
  /** The ring order, for the keyboard (SCREENS §4.6). */
  order: number;
}

export interface Metrics {
  /** SCREENS' range; the ring uses its top, as the canvas mockup does. */
  ring: [number, number];
  center: number;
  first: number;
  second: number;
  hop: [number, number];
  fan: number;
  /** A label's widest (SCREENS §4.4). */
  label: number;
}

/** SCREENS §4.3–4.4: mobile, then desktop. */
export const MOBILE: Metrics = { ring: [105, 120], center: 48, first: 30, second: 12, hop: [60, 90], fan: 25, label: 120 };
export const DESKTOP: Metrics = { ring: [200, 230], center: 66, first: 42, second: 12, hop: [60, 90], fan: 25, label: 170 };

/** The type order of the ring (SCREENS §4.3). */
const TYPE_ORDER = ["topic", "source", "note", "person", "journal_entry", "goal", "milestone", "idea"];
const typeRank = (node: SyncRow) => {
  const i = TYPE_ORDER.indexOf(String(node.type));
  return i < 0 ? TYPE_ORDER.length : i;
};

const rad = (deg: number) => (deg * Math.PI) / 180;

/** 0 at 12 o'clock, growing clockwise (y points down, so -π/2 is up). */
export const clockwise = (a: number) => (((a + Math.PI / 2) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);

/** Angles of the ring's slots: one more than nodes, the one nearest 6 o'clock left free. */
export function ringSlots(count: number, suggestions: number): number[] {
  if (count === 0) return [];
  const step = (2 * Math.PI) / (count + 1);
  // Suggestions are centred on 12 o'clock.
  const start = -Math.PI / 2 - (Math.max(suggestions, 1) - 1) * step * 0.5;
  const all = Array.from({ length: count + 1 }, (_, i) => start + i * step);
  const fromBottom = (a: number) => Math.abs(Math.atan2(Math.sin(a - Math.PI / 2), Math.cos(a - Math.PI / 2)));
  const free = all.reduce((best, a, i) => (fromBottom(a) < fromBottom(all[best]!) - 1e-9 ? i : best), 0);
  return all.filter((_, i) => i !== free);
}

export function radialLayout(graph: LocalGraph, m: Metrics = MOBILE): Placed[] {
  const suggested = graph.first.filter((n) => graph.suggested.has(n.id));
  const rest: { id: string; role: Role }[] = [
    ...graph.first
      .filter((n) => !graph.suggested.has(n.id))
      .map((node, rank) => ({ node, rank }))
      .sort((a, b) => typeRank(a.node) - typeRank(b.node) || a.rank - b.rank)
      .map((r) => ({ id: r.node.id, role: "first" as Role })),
    ...(graph.more > 0 ? [{ id: MORE_ID, role: "more" as Role }] : []),
  ];
  const slots = ringSlots(suggested.length + rest.length, suggested.length);
  // After the suggestions the slots run clockwise; the type order starts at the slot just
  // left of them (the canvas mockup: topic at 10 o'clock, the suggestion, then the paper).
  const after = slots.slice(suggested.length);
  const others = suggested.length && after.length ? [after.at(-1)!, ...after.slice(0, -1)] : after;
  const ring = [
    ...suggested.map((n, i) => ({ id: n.id, role: "suggested" as Role, angle: slots[i]! })),
    ...rest.map((slot, i) => ({ ...slot, angle: others[i]! })),
  ].sort((a, b) => clockwise(a.angle) - clockwise(b.angle));

  const radius = m.ring[1];
  const placed: Placed[] = [
    { id: graph.center.id, role: "center", x: 0, y: 0, size: m.center, labelled: true, order: 0 },
  ];
  const angles = new Map<string, number>();
  ring.forEach((slot, i) => {
    angles.set(slot.id, slot.angle);
    placed.push({
      id: slot.id,
      role: slot.role,
      x: radius * Math.cos(slot.angle),
      y: radius * Math.sin(slot.angle),
      size: slot.role === "more" ? m.first * 0.8 : m.first,
      labelled: true,
      order: i + 1,
    });
  });

  // 2-hop nodes fan out beyond the 1-hop node they're reached through; one reached through
  // two neighbours sits between them, just past the ring.
  const children = new Map<string, string[]>();
  const between: { id: string; parents: string[] }[] = [];
  for (const node of graph.second) {
    const parents = (graph.via.get(node.id) ?? []).filter((id) => angles.has(id));
    if (parents.length >= 2 && spread(parents.map((id) => angles.get(id)!)) <= Math.PI / 2 + 1e-9) {
      between.push({ id: node.id, parents });
    } else if (parents[0]) {
      children.set(parents[0], [...(children.get(parents[0]) ?? []), node.id]);
    }
  }
  let order = ring.length + 1;
  for (const slot of placed.slice(1)) {
    const kids = children.get(slot.id) ?? [];
    const base = angles.get(slot.id)!;
    kids.forEach((id, i) => {
      const k = kids.length;
      const angle = base + (k === 1 ? 0 : rad(-m.fan + (i * 2 * m.fan) / (k - 1)));
      const dist = k === 1 ? (m.hop[0] + m.hop[1]) / 2 : i % 2 ? m.hop[1] : m.hop[0];
      placed.push({
        id,
        role: "second",
        x: slot.x + dist * Math.cos(angle),
        y: slot.y + dist * Math.sin(angle),
        size: m.second,
        labelled: false,
        order: order++,
      });
    });
  }
  for (const { id, parents } of between) {
    const angle = meanAngle(parents.map((p) => angles.get(p)!));
    // As far out as keeps it about midway into 60–90 px from its parents.
    const half = spread(parents.map((p) => angles.get(p)!)) / 2;
    const d = (m.hop[0] + m.hop[1]) / 2;
    const reach = d * d - (radius * Math.sin(half)) ** 2;
    const out = reach > 0 ? radius * Math.cos(half) + Math.sqrt(reach) : radius + m.hop[0];
    placed.push({
      id,
      role: "second",
      x: out * Math.cos(angle),
      y: out * Math.sin(angle),
      size: m.second,
      labelled: false,
      order: order++,
    });
  }
  return nudge(placed, m.label / 2);
}

function meanAngle(angles: number[]): number {
  return Math.atan2(
    angles.reduce((s, a) => s + Math.sin(a), 0),
    angles.reduce((s, a) => s + Math.cos(a), 0),
  );
}

/** The widest gap between any two of the angles, the short way round. */
function spread(angles: number[]): number {
  let widest = 0;
  for (const a of angles) {
    for (const b of angles) widest = Math.max(widest, Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))));
  }
  return widest;
}

/** The space a node needs around it: its shape, or more for a labelled node's tap target. */
const room = (p: Placed) => (p.role === "second" ? p.size / 2 + 3 : Math.max(p.size / 2, 22));

/**
 * A light, deterministic collision nudge (D-065: no d3-force): overlapping nodes are pushed
 * apart along the line between them; the centre never moves. A few fixed passes, before
 * first paint.
 */
export function nudge(placed: Placed[], labelHalf = 60, passes = 24): Placed[] {
  const out = placed.map((p) => ({ ...p }));
  for (let pass = 0; pass < passes; pass++) {
    let moved = false;
    for (let i = 0; i < out.length; i++) {
      for (let j = i + 1; j < out.length; j++) {
        const a = out[i]!;
        const b = out[j]!;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dist = Math.hypot(dx, dy);
        const need = room(a) + room(b);
        if (dist >= need) continue;
        moved = true;
        // Coincident points part along a fixed direction, so the result is the same each time.
        const [ux, uy] = dist > 1e-6 ? [dx / dist, dy / dist] : [Math.cos(i + j), Math.sin(i + j)];
        const push = need - dist;
        const aFixed = a.role === "center";
        const bFixed = b.role === "center";
        const share = aFixed || bFixed ? 1 : 0.5;
        if (!aFixed) {
          a.x -= ux * push * share;
          a.y -= uy * push * share;
        }
        if (!bFixed) {
          b.x += ux * push * share;
          b.y += uy * push * share;
        }
      }
    }
    // Faint 2-hop nodes also keep off the labels under labelled nodes: a label is a
    // capsule as wide as labels get, just below its shape.
    for (const a of out) {
      if (!a.labelled) continue;
      const ly = a.y + a.size / 2 + LABEL_DROP;
      for (const b of out) {
        if (b.role !== "second") continue;
        const lx = Math.min(a.x + labelHalf, Math.max(a.x - labelHalf, b.x));
        const dx = b.x - lx;
        const dy = b.y - ly;
        const dist = Math.hypot(dx, dy);
        const need = LABEL_ROOM + room(b);
        if (dist >= need) continue;
        moved = true;
        const [ux, uy] = dist > 1e-6 ? [dx / dist, dy / dist] : [0, 1];
        b.x += ux * (need - dist);
        b.y += uy * (need - dist);
      }
    }
    if (!moved) break;
  }
  return out;
}

/** A label's middle sits this far below its shape, and keeps this much room around it. */
const LABEL_DROP = 16;
const LABEL_ROOM = 18;

// ---------------------------------------------------------------- Everything

export interface Cluster {
  id: number;
  x: number;
  y: number;
  r: number;
  /** A topic's title if the cluster has one, else its most-linked node's; null when small. */
  label: string | null;
  members: string[];
}

export interface Overview {
  placed: Placed[];
  clusters: Cluster[];
}

/** A tiny seeded generator, so Louvain gives the same communities every time. */
function seeded(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const UNLINKED = -1;

/** Louvain communities over linked edges; nodes with no links share one group (UNLINKED). */
export function communities(nodeIds: string[], links: [string, string][]): Map<string, number> {
  const graph = new Graph({ type: "undirected", multi: false });
  for (const id of [...nodeIds].sort()) graph.addNode(id);
  for (const [a, b] of links) {
    if (a !== b && graph.hasNode(a) && graph.hasNode(b) && !graph.hasEdge(a, b)) graph.addEdge(a, b);
  }
  const found = graph.size ? louvain(graph, { rng: seeded(15), randomWalk: false }) : {};
  const out = new Map<string, number>();
  for (const id of nodeIds) out.set(id, graph.degree(id) === 0 ? UNLINKED : (found[id] ?? UNLINKED));
  return out;
}

export function overviewLayout(
  nodes: SyncRow[],
  links: [string, string][],
  groups: Map<string, number>,
  size = 14,
): Overview {
  const degree = new Map<string, number>();
  for (const [a, b] of links) {
    degree.set(a, (degree.get(a) ?? 0) + 1);
    degree.set(b, (degree.get(b) ?? 0) + 1);
  }
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const members = new Map<number, string[]>();
  for (const node of nodes) {
    const g = groups.get(node.id) ?? UNLINKED;
    members.set(g, [...(members.get(g) ?? []), node.id]);
  }
  const deg = (id: string) => degree.get(id) ?? 0;
  const spacing = size * 2.4;
  const list = [...members.entries()]
    .map(([id, ids]) => ({ id, ids: ids.sort((a, b) => deg(b) - deg(a) || a.localeCompare(b)) }))
    // Biggest first; the unlinked group goes last, on the outside.
    .sort(
      (a, b) =>
        Number(a.id === UNLINKED) - Number(b.id === UNLINKED) ||
        b.ids.length - a.ids.length ||
        a.ids[0]!.localeCompare(b.ids[0]!),
    );

  const clusters: Cluster[] = [];
  const placed: Placed[] = [];
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (const group of list) {
    const r = spacing * Math.sqrt(group.ids.length) + spacing * 0.6;
    let x = 0;
    let y = 0;
    // Greedy packing: walk out along a spiral until the circle fits.
    for (let k = 0; clusters.length && k < 4000; k++) {
      const dist = 6 * Math.sqrt(k) * spacing * 0.5;
      x = dist * Math.cos(k * golden);
      y = dist * Math.sin(k * golden);
      if (clusters.every((c) => Math.hypot(c.x - x, c.y - y) >= c.r + r + spacing)) break;
    }
    clusters.push({ id: group.id, x, y, r, label: clusterLabel(group.id, group.ids, byId, deg), members: group.ids });
    group.ids.forEach((id, k) => {
      const dist = k === 0 ? 0 : spacing * Math.sqrt(k + 0.5);
      placed.push({
        id,
        role: "first",
        x: x + dist * Math.cos(k * golden),
        y: y + dist * Math.sin(k * golden),
        size,
        labelled: true,
        order: placed.length,
      });
    });
  }
  return { placed, clusters };
}

export function clusterLabel(
  group: number,
  ids: string[],
  nodes: Map<string, SyncRow>,
  degree: (id: string) => number,
): string | null {
  if (group === UNLINKED) return "Not linked yet";
  if (ids.length < 3) return null;
  const best = (list: string[]) => [...list].sort((a, b) => degree(b) - degree(a) || a.localeCompare(b))[0];
  const topic = best(ids.filter((id) => nodes.get(id)?.type === "topic"));
  const id = topic ?? best(ids);
  return id ? String(nodes.get(id)?.title ?? "") || null : null;
}
