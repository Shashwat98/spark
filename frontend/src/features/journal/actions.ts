/**
 * What Think with me writes into an entry (P2-19, D-085): each answered question, as it's
 * sent, through the note page's `saveBody` (device first, synced later).
 */

import { type SparkDB, getDB } from "../../lib/db";
import { withTurn } from "../../lib/think";
import { saveBody } from "../note/actions";

/**
 * Write an answered question into the entry, read fresh so nothing typed elsewhere is lost.
 * `sessionStart` (the first answer of a session) adds the session's "Thinking" heading.
 */
export async function saveTurn(
  entryId: string,
  question: string,
  answer: string,
  sessionStart: Date | null,
  db: SparkDB = getDB(),
): Promise<void> {
  const node = await db.nodes.get(entryId);
  if (!node) return;
  await saveBody(entryId, withTurn(String(node.body ?? ""), question, answer, sessionStart), db);
}
