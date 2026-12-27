/**
 * The calendar's search params (P3-14): `?day=2026-12-28` is the day shown (or a day of the
 * week shown), `?view=week` the whole week on a phone, `?plan=<goal>` a plan's proposed times
 * before it starts. In the URL so Back works, and so each can be screenshotted.
 */

import type { DayKey } from "../../lib/dates";

export interface CalendarSearch {
  day?: DayKey;
  view?: "week";
  plan?: string;
}

export function validateCalendarSearch(search: Record<string, unknown>): CalendarSearch {
  const day = search.day;
  const real = typeof day === "string" && /^\d{4}-\d{2}-\d{2}$/.test(day) && !Number.isNaN(Date.parse(day));
  return {
    ...(real ? { day } : {}),
    ...(search.view === "week" ? { view: "week" as const } : {}),
    ...(typeof search.plan === "string" && search.plan ? { plan: search.plan } : {}),
  };
}
