/**
 * The display name (D-019, D-030): a server setting, editable only while the laptop is
 * reachable, cached on the device so the greeting works offline.
 */

import { useLiveQuery } from "dexie-react-hooks";

import { getDB, getMeta, setMeta } from "./db";
import { apiJson, jsonBody } from "./http";

export const DEFAULT_DISPLAY_NAME = "Shash";
const NAME_KEY = "display_name";

export interface ServerSettings {
  display_name: string;
}

async function cache(settings: ServerSettings): Promise<ServerSettings> {
  await setMeta(getDB(), NAME_KEY, settings.display_name);
  return settings;
}

export async function fetchSettings(): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings"));
}

export async function saveDisplayName(name: string): Promise<ServerSettings> {
  return cache(await apiJson<ServerSettings>("/api/settings", jsonBody({ display_name: name }, "PATCH")));
}

/** The name for the greeting, from the device's cache (works offline). */
export function useDisplayName(): string {
  return useLiveQuery(() => getMeta<string>(getDB(), NAME_KEY)) ?? DEFAULT_DISPLAY_NAME;
}
