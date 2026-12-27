/**
 * Server settings (D-019, D-030), editable only while the laptop is reachable and cached on
 * the device so they work offline:
 * - the display name, for the greeting;
 * - the hours a week for all goals (D-094, D-101), for the plan's fit (lib/goalStats.ts);
 * - the free window for goals (P3-11, D-098d): with it, the week's total is its free time;
 * - the minutes kept free around a goal's slot (P3-13, D-113), 15 until changed;
 * - the read calendars' colours, by Google calendar id (P3-14, D-114).
 */

import { useLiveQuery } from "dexie-react-hooks";

import type { Colour } from "./colours";
import { getDB, getMeta, setMeta } from "./db";
import { type FreeWindow, GOAL_FREE_WINDOW_KEY, GOAL_WEEK_MINUTES_KEY } from "./goalStats";
import { DEFAULT_GAP, GOAL_GAP_KEY } from "./goalSlots";
import { apiJson, jsonBody } from "./http";

export const DEFAULT_DISPLAY_NAME = "Shash";
const NAME_KEY = "display_name";
/** The `meta` key caching the read calendars' colours, for the calendar grid. */
export const CALENDAR_COLOURS_KEY = "calendar_colours";

export interface ServerSettings {
  display_name: string;
  /** Minutes; null until it's been asked. */
  goal_week_minutes: number | null;
  /** When goals can have time; null until it's set. */
  goal_free_window: FreeWindow | null;
  /** Minutes kept free between a goal's slot and what's around it. */
  goal_gap_minutes: number;
  calendar_colours: Record<string, Colour>;
}

async function cache(settings: ServerSettings): Promise<ServerSettings> {
  const db = getDB();
  await setMeta(db, NAME_KEY, settings.display_name);
  await setMeta(db, GOAL_WEEK_MINUTES_KEY, settings.goal_week_minutes);
  await setMeta(db, GOAL_FREE_WINDOW_KEY, settings.goal_free_window ?? null);
  await setMeta(db, GOAL_GAP_KEY, settings.goal_gap_minutes ?? DEFAULT_GAP);
  await setMeta(db, CALENDAR_COLOURS_KEY, settings.calendar_colours ?? {});
  return settings;
}

export async function fetchSettings(): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings"));
}

export async function saveDisplayName(name: string): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings", jsonBody({ display_name: name }, "PATCH")));
}

export async function saveGoalWeekMinutes(minutes: number): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings", jsonBody({ goal_week_minutes: minutes }, "PATCH")));
}

/** Save the free window, or clear it with null (then the typed hours count again). */
export async function saveFreeWindow(window: FreeWindow | null): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings", jsonBody({ goal_free_window: window }, "PATCH")));
}

export async function saveGoalGap(minutes: number): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings", jsonBody({ goal_gap_minutes: minutes }, "PATCH")));
}

/** Give a read calendar a colour, or take it away. */
export async function saveCalendarColour(calendarId: string, colour: Colour | null): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings", jsonBody({ calendar_colours: { [calendarId]: colour } }, "PATCH")));
}

/** The read calendars' colours, from the device's cache. */
export function useCalendarColours(): Record<string, Colour> {
  return useLiveQuery(() => getMeta<Record<string, Colour>>(getDB(), CALENDAR_COLOURS_KEY)) ?? {};
}

/** The minutes kept free around a slot, from the device's cache. */
export function useGoalGap(): number {
  return useLiveQuery(async () => (await getMeta<number>(getDB(), GOAL_GAP_KEY)) ?? DEFAULT_GAP) ?? DEFAULT_GAP;
}

/** One side of the free window as Settings edits it. */
export interface StretchDraft {
  on: boolean;
  start: string;
  end: string;
}

export interface WindowDraft {
  weekdays: StretchDraft;
  weekends: StretchDraft;
}

/** D-098d's example, offered when nothing's set yet (both off). */
export function draftOf(window: FreeWindow | null | undefined): WindowDraft {
  const side = (stretch: FreeWindow["weekdays"], start: string, end: string): StretchDraft =>
    stretch ? { on: true, start: stretch.start, end: stretch.end } : { on: false, start, end };
  return { weekdays: side(window?.weekdays, "18:00", "22:00"), weekends: side(window?.weekends, "10:00", "18:00") };
}

const CLOCK = /^([01]\d|2[0-3]):[0-5]\d$/;

/** The window to save, null to clear it (both off), or "invalid" when an end isn't after its
 * start. */
export function windowOf(draft: WindowDraft): FreeWindow | null | "invalid" {
  const side = (s: StretchDraft) => {
    if (!s.on) return null;
    if (!CLOCK.test(s.start) || !CLOCK.test(s.end) || s.end <= s.start) return "invalid" as const;
    return { start: s.start, end: s.end };
  };
  const weekdays = side(draft.weekdays);
  const weekends = side(draft.weekends);
  if (weekdays === "invalid" || weekends === "invalid") return "invalid";
  return weekdays || weekends ? { weekdays, weekends } : null;
}

/** The free window, from the device's cache; null until it's set. */
export function useFreeWindow(): FreeWindow | null | undefined {
  return useLiveQuery(async () => (await getMeta<FreeWindow | null>(getDB(), GOAL_FREE_WINDOW_KEY)) ?? null);
}

/** Hours typed in Settings as whole minutes, or null when it isn't 0–168 hours. */
export function weekMinutesFrom(text: string): number | null {
  const hours = Number(text.trim().replace(",", "."));
  if (!text.trim() || !Number.isFinite(hours) || hours < 0 || hours > 168) return null;
  return Math.round(hours * 60);
}

/** The name for the greeting, from the device's cache (works offline). */
export function useDisplayName(): string {
  return useLiveQuery(() => getMeta<string>(getDB(), NAME_KEY)) ?? DEFAULT_DISPLAY_NAME;
}

/** The hours a week for all goals in minutes, from the device's cache; null until asked. */
export function useGoalWeekMinutes(): number | null | undefined {
  return useLiveQuery(async () => (await getMeta<number | null>(getDB(), GOAL_WEEK_MINUTES_KEY)) ?? null);
}
