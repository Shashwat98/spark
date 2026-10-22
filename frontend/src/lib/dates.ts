/**
 * Local calendar days as "YYYY-MM-DD" strings. Today, tasks and the consistency counts all
 * work in the device's own days: a log at 23:30 belongs to that evening wherever the
 * laptop's clock is. Timestamps are stored in UTC (D-041); only the bucketing is local.
 */

export type DayKey = string;

const pad = (n: number) => String(n).padStart(2, "0");

/** The local day a moment falls on. */
export function dayKey(moment: Date | string = new Date()): DayKey {
  const d = typeof moment === "string" ? new Date(moment) : moment;
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** Local midnight at the start of a day. */
export function startOfDay(day: DayKey): Date {
  const [y, m, d] = day.split("-").map(Number);
  return new Date(y!, m! - 1, d!);
}

export function addDays(day: DayKey, n: number): DayKey {
  const d = startOfDay(day);
  d.setDate(d.getDate() + n);
  return dayKey(d);
}

/** Whole days from `a` to `b` (positive when b is later). Safe across DST changes. */
export function daysBetween(a: DayKey, b: DayKey): number {
  const utc = (day: DayKey) => {
    const [y, m, d] = day.split("-").map(Number);
    return Date.UTC(y!, m! - 1, d!);
  };
  return Math.round((utc(b) - utc(a)) / 86_400_000);
}

/** ISO weekday: 1 = Monday … 7 = Sunday (D-025's cadence_days). */
export function isoWeekday(day: DayKey): number {
  return startOfDay(day).getDay() || 7;
}

/** The Monday that starts the day's week. */
export function startOfWeek(day: DayKey): DayKey {
  return addDays(day, 1 - isoWeekday(day));
}

/** Midday on a day: the time a backdated log is stored at, safely inside that day. */
export function middayOf(day: DayKey): Date {
  const d = startOfDay(day);
  d.setHours(12);
  return d;
}
