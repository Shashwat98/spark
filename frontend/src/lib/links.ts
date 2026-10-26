/**
 * Links between nodes on the device (P2-06, D-068, D-072). Every change goes through the
 * repository, so it works offline and syncs later like any other row.
 *
 * - Keep or dismiss the laptop's suggestions; Undo puts the suggestion back.
 * - Link two nodes by hand (`manual`), or unlink them.
 * - `mentions` come from [[links]] in a note's text (lib/wikilinks.ts), not from here.
 */

import { type SparkDB, type SyncRow, getDB } from "./db";
import { create, remove, update } from "./repo";

export type LinkType = "relates_to" | "derived_from" | "supports_goal" | "part_of" | "contradicts" | "extends";

export class NotASuggestion extends Error {}
export class MentionsAreText extends Error {
  constructor() {
    super("Mentions come from [[links]] in a note’s text; edit the text instead.");
  }
}

async function suggestion(id: string, db: SparkDB): Promise<SyncRow> {
  const edge = await db.edges.get(id);
  if (!edge || edge.deleted_at || !["suggested", "kept", "dismissed"].includes(String(edge.status))) {
    throw new NotASuggestion(`Edge ${id} isn't a suggestion`);
  }
  return edge;
}

/**
 * Is this a suggestion to show? Untouched suggestions fade after 30 days (`expires_at`,
 * set by the laptop): nothing deletes them, they're just no longer shown (D-077).
 */
export function isLiveSuggestion(edge: SyncRow, now: Date = new Date()): boolean {
  if (edge.deleted_at || edge.status !== "suggested") return false;
  return !edge.expires_at || new Date(String(edge.expires_at)).getTime() > now.getTime();
}

/** Keep a suggested link. Toast "Linked · Undo" (SCREENS §4.6). */
export async function keepSuggestion(id: string, db: SparkDB = getDB()): Promise<SyncRow> {
  await suggestion(id, db);
  return update("edges", id, { status: "kept" }, db);
}

/** Dismiss a suggested link: the pair is never suggested again. Toast "Dismissed · Undo". */
export async function dismissSuggestion(id: string, db: SparkDB = getDB()): Promise<SyncRow> {
  await suggestion(id, db);
  return update("edges", id, { status: "dismissed" }, db);
}

/** Undo of Keep or Dismiss: the suggestion comes back. */
export async function restoreSuggestion(id: string, db: SparkDB = getDB()): Promise<SyncRow> {
  await suggestion(id, db);
  return update("edges", id, { status: "suggested" }, db);
}

/** Link two nodes by hand. */
export function linkNodes(
  src: string,
  dst: string,
  type: LinkType = "relates_to",
  db: SparkDB = getDB(),
): Promise<SyncRow> {
  if (src === dst) throw new Error("A note can't link to itself.");
  return create("edges", { src, dst, type, status: "manual" }, db);
}

/** Unlink (a tombstone, so Undo can restore it). */
export async function unlink(id: string, db: SparkDB = getDB()): Promise<SyncRow> {
  const edge = await db.edges.get(id);
  if (edge?.type === "mentions") throw new MentionsAreText();
  return remove("edges", id, db);
}
