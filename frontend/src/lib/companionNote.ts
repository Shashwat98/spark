/**
 * Today's companion note from the laptop (P2-23, SCREENS §2.2, D-089).
 *
 * The device asks for the day's note when Today opens and after a sync, while the laptop's
 * AI can run. The laptop answers at once when its note still stands, or writes one (a job
 * this polls). The note is kept on the device for the day, so it shows offline too; with
 * none yet, Today keeps its canned line. Nothing here blocks Today.
 */

import type { components } from "./api-types";
import type { DayKey } from "./dates";
import { type SparkDB, getDB, getMeta, setMeta } from "./db";
import { apiJson, jsonBody } from "./http";

export type NoteReply = components["schemas"]["NoteOut"];

const CACHED = "today.companion_note";
const POLL_MS = 1500;
const MAX_POLLS = 80; // two minutes: the first note of a day can wait behind other work

export interface CachedNote {
  day: DayKey;
  text: string;
}

export async function cachedNote(day: DayKey, db: SparkDB = getDB()): Promise<string | null> {
  const note = await getMeta<CachedNote>(db, CACHED);
  return note && note.day === day ? note.text : null;
}

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

let asking: Promise<void> | null = null;

/** Ask the laptop for the day's note and keep it; one ask at a time. Errors are quiet. */
export function refreshNote(day: DayKey, db: SparkDB = getDB(), fetchImpl?: typeof fetch): Promise<void> {
  asking ??= (async () => {
    try {
      let reply = await apiJson<NoteReply>("/api/companion/note", jsonBody({ day }), fetchImpl);
      if (reply.text) await setMeta(db, CACHED, { day, text: reply.text });
      for (let i = 0; i < MAX_POLLS && reply.status === "queued" && reply.job_id; i++) {
        await pause(POLL_MS);
        reply = await apiJson<NoteReply>(`/api/companion/note/${reply.job_id}`, {}, fetchImpl);
      }
      if (reply.status === "done" && reply.text) await setMeta(db, CACHED, { day, text: reply.text });
    } catch {
      // the laptop went away: the cached or canned line stays
    } finally {
      asking = null;
    }
  })();
  return asking;
}
