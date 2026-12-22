import { describe, expect, it } from "vitest";

import cases from "./graph.cases.json";
import type { SyncRow } from "./db";
import { defaultCenter, edgesByNode, localGraph } from "./graph";

interface CaseNode {
  id: string;
  type?: string;
  status?: string;
  created?: number;
  area?: string;
  deleted?: boolean;
  draft?: boolean;
}
interface CaseEdge {
  src: string;
  dst: string;
  type?: string;
  status?: string;
  ago?: number;
  score?: number;
  expires?: number;
  deleted?: boolean;
}

const NOW = new Date(cases.now);
const at = (minutes: number) => new Date(NOW.getTime() + minutes * 60_000).toISOString();

function rows(c: { nodes: CaseNode[]; edges: CaseEdge[] }) {
  const nodes = new Map<string, SyncRow>(
    c.nodes.map((n) => [
      n.id,
      ({
        id: n.id,
        type: n.type ?? "note",
        title: n.id,
        status: n.status ?? "active",
        area_id: n.area ?? null,
        created_at: at(-(n.created ?? 1000)),
        updated_at: at(-(n.created ?? 1000)),
        deleted_at: n.deleted ? at(-1) : null,
        metadata: n.draft ? { draft: true } : {},
        origin_device: "test",
      }) as SyncRow,
    ]),
  );
  const edges = c.edges.map(
    (e) =>
      ({
        id: `${e.src}>${e.dst}`,
        src: e.src,
        dst: e.dst,
        type: e.type ?? "relates_to",
        status: e.status ?? "manual",
        score: e.score ?? null,
        expires_at: e.expires === undefined ? null : at(e.expires),
        created_at: at(-(e.ago ?? 10)),
        updated_at: at(-(e.ago ?? 10)),
        deleted_at: e.deleted ? at(-1) : null,
        origin_device: "test",
      }) as SyncRow,
  );
  return { nodes, edges };
}

describe("the local graph matches the shared cases", () => {
  it.each(cases.cases)("$name", (c) => {
    const { nodes, edges } = rows(c);
    const filters = "filters" in c ? (c.filters as { types?: string[]; area?: string; since?: number }) : undefined;
    const graph = localGraph(c.center, nodes, edgesByNode(edges), {
      hops: ("hops" in c ? c.hops : 1) as 1 | 2,
      now: NOW,
      filters: filters && {
        types: filters.types ? new Set(filters.types) : null,
        areas: filters.area ? new Set([filters.area]) : null,
        since: filters.since ? new Date(at(-filters.since)) : null,
      },
    })!;
    expect({
      first: graph.first.map((n) => n.id),
      suggested: [...graph.suggested].sort(),
      more: graph.more,
      second: graph.second.map((n) => n.id),
      via: Object.fromEntries(graph.via),
      edges: graph.edges.map((e) => `${e.src}>${e.dst}`).sort(),
    }).toEqual(c.expect);
  });
});

describe("the device's own rules", () => {
  const paper = {
    nodes: [{ id: "idea", type: "idea" }, { id: "paper", type: "source", status: "suggested" }, { id: "note" }],
    edges: [
      { src: "paper", dst: "idea", status: "suggested", score: 0.9 },
      { src: "idea", dst: "note", status: "suggested", score: 0.5 },
    ],
  };

  it("leaves research matches to the feed unless asked", () => {
    const { nodes, edges } = rows(paper);
    const device = localGraph("idea", nodes, edgesByNode(edges), { now: NOW })!;
    const laptop = localGraph("idea", nodes, edgesByNode(edges), { now: NOW, matches: true })!;
    expect(device.first.map((n) => n.id)).toEqual(["note"]);
    expect(laptop.first.map((n) => n.id)).toEqual(["paper", "note"]);
  });

  it("opens the ring wider when the cluster is expanded, within ~40 elements", () => {
    const many = Array.from({ length: 30 }, (_, i) => `n${String(i).padStart(2, "0")}`);
    const { nodes, edges } = rows({
      nodes: [{ id: "c" }, ...many.map((id) => ({ id }))],
      edges: many.map((id, i) => ({ src: "c", dst: id, ago: 100 - i })),
    });
    const closed = localGraph("c", nodes, edgesByNode(edges), { now: NOW })!;
    const open = localGraph("c", nodes, edgesByNode(edges), { now: NOW, expanded: true })!;
    expect([closed.first.length, closed.more]).toEqual([12, 18]);
    expect([open.first.length, open.more]).toEqual([24, 6]);
  });

  it("has nothing to draw around a deleted or missing node", () => {
    const { nodes, edges } = rows({ nodes: [{ id: "gone", deleted: true }], edges: [] });
    expect(localGraph("gone", nodes, edgesByNode(edges))).toBeNull();
    expect(localGraph("missing", nodes, edgesByNode(edges))).toBeNull();
  });

  it("opens on the newest idea, else the newest node", () => {
    const { nodes } = rows({
      nodes: [
        { id: "old-idea", type: "idea", created: 500 },
        { id: "new-idea", type: "idea", created: 100 },
        { id: "newest-note", created: 1 },
        { id: "paper", type: "source", status: "suggested", created: 0 },
      ],
      edges: [],
    });
    expect(defaultCenter(nodes.values())).toBe("new-idea");
    nodes.delete("old-idea");
    nodes.delete("new-idea");
    expect(defaultCenter(nodes.values())).toBe("newest-note");
    expect(defaultCenter([])).toBeNull();
  });
});
