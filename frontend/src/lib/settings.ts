/**
 * Server settings (D-019, D-030), editable only while the laptop is reachable and cached on
 * the device so they work offline:
 * - the display name, for the greeting;
 * - the hours a week for all goals (D-094, D-101), for the plan's fit (lib/goalStats.ts).
 */

import { useLiveQuery } from "dexie-react-hooks";

import { getDB, getMeta, setMeta } from "./db";
import { GOAL_WEEK_MINUTES_KEY } from "./goalStats";
import { apiJson, jsonBody } from "./http";

export const DEFAULT_DISPLAY_NAME = "Shash";
const NAME_KEY = "display_name";

export interface ServerSettings {
  display_name: string;
  /** Minutes; null until it's been asked. */
  goal_week_minutes: number | null;
}

async function cache(settings: ServerSettings): Promise<ServerSettings> {
  const db = getDB();
  await setMeta(db, NAME_KEY, settings.display_name);
  await setMeta(db, GOAL_WEEK_MINUTES_KEY, settings.goal_week_minutes);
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
