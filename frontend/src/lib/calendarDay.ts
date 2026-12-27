/**
 * Google Calendar events on the device (P3-11, D-097): read from Dexie's `calendar_events`,
 * which only the laptop writes and the device pulls. Offline, they're what the device last
 * had. Read only: nothing here writes, and nothing goes to Google.
 *
 * Days are the device's own (as Today's are); event times are stored in UTC.
 */

import { type DayKey, addDays, startOfDay } from "./dates";
import { getDB, type SparkDB, type SyncRow } from "./db";

/** A pulled `calendar_events` row (`CalendarEventOut` on the laptop; it isn't in the API's
 * schema, since only sync carries it, so rows are read loosely as `goalStats.ts` does). */
export type CalendarEventRow = SyncRow;

const text = (row: SyncRow, key: string) => row[key] as string | null | undefined;

export interface AllDayEvent {
  id: string;
  title: string;
  calendar: string;
}

/** A timed event as it falls on one day. */
export interface DayEvent {
  id: string;
  title: string;
  /** The Google calendar it's in. */
  calendar: string;
  /** Milliseconds, clipped to the day. */
  from: number;
  to: number;
  /** "10:00–10:30", "Until 09:00", "From 23:00". */
  label: string;
}

export interface CalendarDay {
  /** All-day events (and timed ones covering the whole day): one line at the top. */
  allDay: AllDayEvent[];
  /** Timed events, in time order. */
  timed: DayEvent[];
}

const pad = (n: number) => String(n).padStart(2, "0");

/** "09:05": Spark writes times as 24-hour clock times (P3-13's "19:00"). */
export function clock(ms: number): string {
  const d = new Date(ms);
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Events a Spark task wrote are shown as the task, never twice (P3-12). */
const shown = (e: CalendarEventRow) => e.deleted_at == null && e.spark_task_id == null;

/** The day's events: all-day ones by title, timed ones clipped to the day and in order. */
export function eventsOn(rows: readonly CalendarEventRow[], day: DayKey): CalendarDay {
  const start = startOfDay(day).getTime();
  const end = startOfDay(addDays(day, 1)).getTime();
  const allDay: (AllDayEvent & { at: number })[] = [];
  const timed: DayEvent[] = [];
  for (const e of rows) {
    if (!shown(e)) continue;
    const own = { id: String(e.id), title: String(e.title), calendar: String(e.calendar_id) };
    if (e.all_day) {
      const first = text(e, "start_date")!;
      const after = text(e, "end_date")!; // exclusive
      if (first <= day && day < after) allDay.push({ ...own, at: 0 });
      continue;
    }
    const from = Date.parse(text(e, "starts_at")!);
    const to = Date.parse(text(e, "ends_at")!);
    if (!(from < end && to > start) && !(from === to && from >= start && from < end)) continue;
    const before = from < start;
    const after = to > end;
    if (before && after) {
      allDay.push({ ...own, at: from });
      continue;
    }
    const label = before ? `Until ${clock(to)}` : after ? `From ${clock(from)}` : from === to ? clock(from) : `${clock(from)}–${clock(to)}`;
    timed.push({ ...own, from: Math.max(from, start), to: Math.min(to, end), label });
  }
  timed.sort((a, b) => a.from - b.from || a.to - b.to || a.title.localeCompare(b.title));
  allDay.sort((a, b) => a.at - b.at || a.title.localeCompare(b.title));
  return { allDay: allDay.map(({ id, title, calendar }) => ({ id, title, calendar })), timed };
}

export async function calendarRows(db: SparkDB = getDB()): Promise<CalendarEventRow[]> {
  return db.calendar_events.toArray();
}
