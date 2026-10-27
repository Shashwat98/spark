/**
 * Today's header words: the greeting (SCREENS §2.1) and the companion's note (§2.2,
 * D-034, D-089). The laptop writes the day's note from computed facts (P2-23); until it has,
 * or offline with none kept, a calm, non-numeric canned line, one per day; the welcome-back
 * line after 3+ days away comes first. Never about a missed day, a broken streak or a target
 * not met.
 */

import { useLiveQuery } from "dexie-react-hooks";
import { useEffect } from "react";

import { useConnection } from "../../app/devState";
import { cachedNote, refreshNote } from "../../lib/companionNote";
import { aiUnavailableReason } from "../../lib/connection";
import { type DayKey, daysBetween } from "../../lib/dates";
import { type SparkDB, getDB, getMeta, setMeta } from "../../lib/db";

/** 05–12 morning, 12–17 afternoon, 17–22 evening, 22–05 "Still up". */
export function greetingFor(hour: number): string {
  if (hour >= 5 && hour < 12) return "Good morning";
  if (hour >= 12 && hour < 17) return "Good afternoon";
  if (hour >= 17 && hour < 22) return "Good evening";
  return "Still up";
}

export const WELCOME_BACK = "Welcome back. No catching up needed: let’s just log today.";

/** The canned set (SCREENS §2.2's example first). Calm, non-numeric, no guilt. */
export const CANNED_LINES = [
  "Small steps count. Log what you can.",
  "No need to get it all. A little is plenty.",
  "Take today as it comes.",
  "A few taps is all today needs.",
  "Notice one thing you did today. That counts.",
  "Go gently. I’ll be here when you’re ready.",
  "A quiet day is still worth a line.",
] as const;

/** One line per day, so the note stays put while the day lasts. */
export function cannedLine(day: DayKey): string {
  const index = daysBetween("2026-01-01", day);
  return CANNED_LINES[((index % CANNED_LINES.length) + CANNED_LINES.length) % CANNED_LINES.length]!;
}

/** "3+ days without opening the app" (§2.2): the last open was at least 3 days before. */
export const AWAY_DAYS = 3;

const LAST_OPENED = "today.last_opened";
const WELCOME_ON = "today.welcome_back_on";

/**
 * Record that Today was opened on `day`. When the previous open was 3+ days earlier, the
 * rest of the day's note is the welcome-back line (kept, so a reload doesn't lose it).
 */
export async function recordOpen(day: DayKey, db: SparkDB = getDB()): Promise<void> {
  const last = await getMeta<DayKey>(db, LAST_OPENED);
  if (last === day) return;
  if (last && daysBetween(last, day) >= AWAY_DAYS) await setMeta(db, WELCOME_ON, day);
  await setMeta(db, LAST_OPENED, day);
}

/** Welcome back after 3+ days away; else the laptop's note for the day; else a canned line. */
export async function noteFor(day: DayKey, db: SparkDB = getDB()): Promise<string> {
  if ((await getMeta<DayKey>(db, WELCOME_ON)) === day) return WELCOME_BACK;
  return (await cachedNote(day, db)) ?? cannedLine(day);
}

export function useCompanionNote(day: DayKey): string | undefined {
  const connection = useConnection();
  const canAsk = !aiUnavailableReason(connection) && !connection.signedOut;
  useEffect(() => {
    void recordOpen(day);
  }, [day]);
  // Ask the laptop on opening and after each sync (it decides whether to write a new one).
  useEffect(() => {
    if (canAsk) void refreshNote(day);
  }, [day, canAsk, connection.lastSyncedAt]);
  return useLiveQuery(() => noteFor(day), [day]);
}
