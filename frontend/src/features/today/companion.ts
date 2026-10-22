/**
 * Today's header words: the greeting (SCREENS §2.1) and the companion's note (§2.2,
 * D-034). Phase 1 has no LLM, so the note is a calm, non-numeric canned line, one per day,
 * or the welcome-back line after 3+ days away. Never about a missed day, a broken streak
 * or a target not met. TODO(phase-2): the laptop writes the note; these stay the fallback.
 */

import { useLiveQuery } from "dexie-react-hooks";
import { useEffect } from "react";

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

export async function noteFor(day: DayKey, db: SparkDB = getDB()): Promise<string> {
  return (await getMeta<DayKey>(db, WELCOME_ON)) === day ? WELCOME_BACK : cannedLine(day);
}

export function useCompanionNote(day: DayKey): string | undefined {
  useEffect(() => {
    void recordOpen(day);
  }, [day]);
  return useLiveQuery(() => noteFor(day), [day]);
}
