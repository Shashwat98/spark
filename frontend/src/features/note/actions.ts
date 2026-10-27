/**
 * What the note page changes (P2-14, SCREENS §6). Every write goes through the repository,
 * so it's saved on the device first and synced later, and keeps the node's `[[link]]`
 * mentions in step the way the laptop does (`afterNodeSaved`, D-072).
 */

import { type SparkDB, type SyncRow, getDB } from "../../lib/db";
import { dismissSuggestion, keepSuggestion, restoreSuggestion } from "../../lib/links";
import { create, remove, restore, update } from "../../lib/repo";
import { showToast } from "../../lib/toast";
import { afterNodeSaved } from "../../lib/wikilinks";

async function saveNode(
  nodeId: string,
  patch: Record<string, unknown>,
  db: SparkDB = getDB(),
): Promise<SyncRow> {
  const row = await update("nodes", nodeId, patch, db);
  await afterNodeSaved(nodeId, { changed: Object.keys(patch) }, db);
  return row;
}

/** The body, saved as typed (debounced by the editor). A changed text is read again. */
export async function saveBody(nodeId: string, body: string, db: SparkDB = getDB()): Promise<SyncRow | null> {
  const node = await db.nodes.get(nodeId);
  if (!node) return null;
  const next = body.trim() ? body : null;
  if ((node.body ?? null) === next) return node;
  const metadata = { ...((node.metadata as Record<string, unknown> | undefined) ?? {}), processed: false };
  return saveNode(nodeId, { body: next, metadata }, db);
}

export function rename(nodeId: string, title: string, db: SparkDB = getDB()): Promise<SyncRow> {
  return saveNode(nodeId, { title: title.trim() }, db);
}

export function changeType(nodeId: string, type: string, db: SparkDB = getDB()): Promise<SyncRow> {
  return saveNode(nodeId, { type }, db);
}

export function moveToArea(nodeId: string, areaId: string | null, db: SparkDB = getDB()): Promise<SyncRow> {
  return saveNode(nodeId, { area_id: areaId }, db);
}

/** Delete is a tombstone, so Undo can bring it back with its links (no confirm, D-036). */
export async function deleteNode(nodeId: string, db: SparkDB = getDB()): Promise<void> {
  await remove("nodes", nodeId, db);
  await afterNodeSaved(nodeId, { changed: ["deleted_at"] }, db);
}

export async function undeleteNode(nodeId: string, db: SparkDB = getDB()): Promise<void> {
  await restore("nodes", nodeId, db);
  await afterNodeSaved(nodeId, { changed: ["deleted_at"] }, db);
}

/** Tapping an unresolved `[[Title]]` makes an empty note with that title (D-066). */
export async function createNoteTitled(title: string, db: SparkDB = getDB()): Promise<SyncRow> {
  const node = await create(
    "nodes",
    {
      type: "note",
      title: title.trim(),
      body: null,
      area_id: null,
      private: false,
      source_url: null,
      status: "active",
      metadata: { processed: false },
    },
    db,
  );
  await afterNodeSaved(node.id, { created: true }, db);
  return node;
}

/** Keep a suggested link, with "Linked · Undo" (SCREENS §4.6). Works offline (queued). */
export async function keepWithUndo(edgeId: string): Promise<void> {
  await keepSuggestion(edgeId);
  showToast("Linked", () => void restoreSuggestion(edgeId));
}

/** Dismiss a suggested link, with "Dismissed · Undo". The pair is never suggested again. */
export async function dismissWithUndo(edgeId: string): Promise<void> {
  await dismissSuggestion(edgeId);
  showToast("Dismissed", () => void restoreSuggestion(edgeId));
}
