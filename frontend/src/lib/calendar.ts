/**
 * Google Calendar in Settings (P3-10, D-097, D-108). Laptop-only state, so it goes through
 * the API, never Dexie: the connection, the calendars to read, Disconnect. Connect is a page
 * navigation in the laptop's browser (Google's consent page, then back to Settings with
 * `?calendar=…`); the phone shows the state and says where to connect.
 */

import type { components } from "./api-types";
import type { ConnectionState } from "./connection";
import { laptopUnavailableReason } from "./connection";
import { apiJson, jsonBody } from "./http";
import { timeAgo } from "./time";

export type CalendarStatus = components["schemas"]["CalendarStatusOut"];

/** The state, with the calendars fresh from Google when it can be reached. */
export function fetchCalendars(): Promise<CalendarStatus> {
  return apiJson<CalendarStatus>("/api/calendar/calendars");
}

export function chooseCalendars(read: Record<string, boolean>): Promise<CalendarStatus> {
  return apiJson<CalendarStatus>("/api/calendar/calendars", jsonBody({ read }, "PATCH"));
}

/** Sync now, both ways (P3-11, P3-12); the worker also does every 10 minutes. The
 * events then reach this device with its next sync. */
export function syncCalendar(): Promise<CalendarStatus> {
  return apiJson<CalendarStatus>("/api/calendar/sync", { method: "POST" });
}

/** Choose a calendar to read or not, then read at once so its events come without waiting. */
export async function chooseAndSync(read: Record<string, boolean>): Promise<CalendarStatus> {
  await chooseCalendars(read);
  return syncCalendar();
}

/** "Send timed tasks to Google Calendar" (P3-12), then sync at once: on sends them, off takes
 * the ones still to come out of the Spark calendar. */
export async function sendTasksAndSync(on: boolean): Promise<CalendarStatus> {
  await apiJson<CalendarStatus>("/api/calendar", jsonBody({ send_tasks: on }, "PATCH"));
  return syncCalendar();
}

export function disconnectCalendar(): Promise<CalendarStatus> {
  return apiJson<CalendarStatus>("/api/calendar/disconnect", { method: "POST" });
}

const LOOPBACK = new Set(["127.0.0.1", "localhost", "[::1]", "::1"]);

/** Google can only come back to the laptop itself, so Connect works in its browser only. */
export const onLaptop = (hostname: string) => LOOPBACK.has(hostname);

/** Where Connect goes: the API starts Google's consent page and comes back to `back`. */
export function connectHref(back: string): string {
  return `/api/calendar/connect?return_to=${encodeURIComponent(back)}`;
}

/** Why the calendar can't be changed from here, or null. */
export function calendarBlocker(connection: ConnectionState): string | null {
  const offline = laptopUnavailableReason(connection);
  if (offline) return offline;
  if (connection.signedOut) return "Sign in to see it";
  return null;
}

/** The sync line once connected: "Not synced yet", "Synced 2 min ago", or the problem. */
export function calendarSyncLine(status: CalendarStatus, now: Date = new Date()): string {
  if (status.problem) return `${status.problem} · will retry`;
  if (!status.last_synced_at) return "Not synced yet";
  return `Synced ${timeAgo(status.last_synced_at, now)}`;
}

/** The toast after coming back from Google's page (`?calendar=…`), or null. */
export function returnedMessage(outcome: string | null): string | null {
  switch (outcome) {
    case "connected":
      return "Google Calendar is connected";
    case "denied":
      return "Nothing was connected";
    case "no_scope":
      return "Spark needs the calendar box ticked on Google’s page";
    case "unreachable":
      return "Couldn’t reach Google. Try again in a moment";
    case "failed":
      return "Google didn’t finish connecting. Try again";
    default:
      return null;
  }
}
