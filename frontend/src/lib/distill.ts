/**
 * Distill to brain (P2-20, SCREENS §9.4, D-086), read and written on the device.
 *
 * - **Asking** is a `distill_requested` event, online or offline alike (D-023): it syncs,
 *   and the laptop answers with proposals. Offline it simply waits ("Distill when the
 *   laptop's back").
 * - **Proposals** are suggested notes or ideas (`metadata.distill`), linked to the entry by
 *   a suggested `derived_from` edge and to at most two items by suggested `relates_to`
 *   edges. They sync here, so Keep, Edit and Drop work offline.
 * - **Answered:** the laptop writes `metadata.distill` on the entry (the request and when),
 *   so "Nothing new to keep" can be told from "still waiting".
 */

import { type SparkDB, type SyncRow, getDB } from "./db";
import { create, update } from "./repo";
import { showToast } from "./toast";

export interface ProposalLink {
  edge: SyncRow;
  node: SyncRow;
}

export interface Proposal {
  node: SyncRow;
  derived: SyncRow;
  links: ProposalLink[];
}

export interface DistillState {
  /** A request the laptop hasn't answered yet. */
  pending: boolean;
  /** The laptop has answered at least once. */
  answered: boolean;
  proposals: Proposal[];
  /** Notes and ideas kept from this entry. */
  kept: number;
}

const meta = (row: SyncRow | undefined) => (row?.metadata ?? {}) as Record<string, unknown>;
const live = (row: SyncRow | undefined): row is SyncRow => Boolean(row) && !row!.deleted_at;

function answer(entry: SyncRow): { event_id?: string; at?: string } {
  return (meta(entry).distill ?? {}) as { event_id?: string; at?: string };
}

/** Where this entry's Distill stands, from what's on the device. */
export function distillState(
  entry: SyncRow,
  nodes: Map<string, SyncRow>,
  edges: SyncRow[],
  events: SyncRow[],
): DistillState {
  const done = answer(entry);
  const answeredAt = done.at ? Date.parse(done.at) : null;
  const pending = events.some(
    (e) =>
      live(e) &&
      e.kind === "distill_requested" &&
      e.node_id === entry.id &&
      e.id !== done.event_id &&
      (answeredAt === null || Date.parse(e.created_at) > answeredAt),
  );
  const proposals: Proposal[] = [];
  let kept = 0;
  for (const derived of edges) {
    if (!live(derived) || derived.type !== "derived_from" || derived.dst !== entry.id) continue;
    const node = nodes.get(String(derived.src));
    if (!live(node) || !("distill" in meta(node))) continue;
    if (node.status === "active" && derived.status === "kept") kept += 1;
    if (node.status !== "suggested") continue;
    const links = edges
      .filter((e) => live(e) && e.src === node.id && e.type === "relates_to" && e.status === "suggested")
      .map((edge) => ({ edge, node: nodes.get(String(edge.dst)) }))
      .filter((l): l is ProposalLink => live(l.node));
    proposals.push({ node, derived, links });
  }
  proposals.sort((a, b) => a.node.id.localeCompare(b.node.id));
  return { pending, answered: Boolean(done.event_id), proposals, kept };
}

export interface DistillInputs {
  nodes: Map<string, SyncRow>;
  edges: SyncRow[];
  events: SyncRow[];
}

/** What `distillState` reads for these entries, from the device store. */
export async function distillInputs(entryIds: string[], db: SparkDB = getDB()): Promise<DistillInputs> {
  const derived = await db.edges.where("dst").anyOf(entryIds).filter((e) => e.type === "derived_from").toArray();
  const proposalIds = [...new Set(derived.map((e) => String(e.src)))];
  const links = proposalIds.length
    ? await db.edges.where("src").anyOf(proposalIds).filter((e) => e.type === "relates_to").toArray()
    : [];
  const ids = [...new Set([...proposalIds, ...links.map((e) => String(e.dst))])];
  const nodes = new Map((await db.nodes.bulkGet(ids)).filter((n): n is SyncRow => Boolean(n)).map((n) => [n.id, n]));
  const wanted = new Set(entryIds);
  const events = await db.events
    .where("kind")
    .equals("distill_requested")
    .filter((e) => wanted.has(String(e.node_id)))
    .toArray();
  return { nodes, edges: [...derived, ...links], events };
}

/** Ask for proposals: a synced event, answered when it reaches the laptop. */
export function requestDistill(entryId: string, db: SparkDB = getDB()): Promise<SyncRow> {
  return create(
    "events",
    {
      ts: new Date().toISOString(),
      kind: "distill_requested",
      metric_id: null,
      task_id: null,
      node_id: entryId,
      value_num: null,
      value_text: null,
      payload: {},
    },
    db,
  );
}

export interface ProposalEdits {
  type?: "note" | "idea";
  title?: string;
  body?: string;
  /** Links removed in Edit (their target ids). */
  unlinked?: string[];
}

async function setAll(p: Proposal, status: "suggested" | "kept" | "dismissed", unlinked: string[], db: SparkDB) {
  await update("edges", p.derived.id, { status }, db);
  for (const link of p.links) {
    const removed = unlinked.includes(link.node.id);
    await update("edges", link.edge.id, { status: status === "kept" && removed ? "dismissed" : status }, db);
  }
}

/** Keep: the proposal joins the brain (with any edits), linked to the entry and its items. */
export async function keepProposal(p: Proposal, edits: ProposalEdits = {}, db: SparkDB = getDB()): Promise<void> {
  const patch: Record<string, unknown> = { status: "active" };
  if (edits.type && edits.type !== p.node.type) patch.type = edits.type;
  if (edits.title?.trim() && edits.title.trim() !== p.node.title) patch.title = edits.title.trim();
  if (edits.body !== undefined && edits.body.trim() !== String(p.node.body ?? "")) patch.body = edits.body.trim() || null;
  await update("nodes", p.node.id, patch, db);
  await setAll(p, "kept", edits.unlinked ?? [], db);
}

/** Drop: archived, its links dismissed. */
export async function dropProposal(p: Proposal, db: SparkDB = getDB()): Promise<void> {
  await update("nodes", p.node.id, { status: "archived" }, db);
  await setAll(p, "dismissed", [], db);
}

/** Undo of Keep or Drop: a proposal again (sync accepts this for proposals, D-086). */
export async function restoreProposal(p: Proposal, db: SparkDB = getDB()): Promise<void> {
  await update("nodes", p.node.id, { status: "suggested", type: p.node.type, title: p.node.title, body: p.node.body }, db);
  await setAll(p, "suggested", [], db);
}

/** Keep these, with a toast "Kept {n} · Undo". */
export async function keepWithUndo(ps: Proposal[], edits: ProposalEdits = {}, db: SparkDB = getDB()): Promise<void> {
  for (const p of ps) await keepProposal(p, ps.length === 1 ? edits : {}, db);
  showToast(`Kept ${ps.length}`, () => void Promise.all(ps.map((p) => restoreProposal(p, db))));
}

export async function dropWithUndo(p: Proposal, db: SparkDB = getDB()): Promise<void> {
  await dropProposal(p, db);
  showToast("Dropped", () => void restoreProposal(p, db));
}

const WORDS = ["Nothing", "One thing", "Two things", "Three things", "Four things", "Five things"];

/** "{Three} things worth keeping from tonight." (SCREENS §9.4) */
export function proposalsLine(count: number, entryCreated: string, now: Date = new Date()): string {
  const made = new Date(entryCreated);
  const sameDay = made.toDateString() === now.toDateString();
  const h = made.getHours();
  const when = !sameDay ? "this entry" : h >= 17 || h < 5 ? "tonight" : h >= 12 ? "this afternoon" : "this morning";
  return `${WORDS[Math.min(count, 5)]} worth keeping from ${when}.`;
}

/**
 * The list row's meta (SCREENS §9.1): "2 notes kept", "Thought it through with Spark", or
 * "Not distilled"; nothing for an entry distilled with nothing kept.
 */
export function entryMeta(state: Pick<DistillState, "kept" | "answered" | "pending">, thought: boolean): string | null {
  if (state.kept > 0) return `${state.kept} ${state.kept === 1 ? "note" : "notes"} kept`;
  if (thought) return "Thought it through with Spark";
  return state.answered || state.pending ? null : "Not distilled";
}
