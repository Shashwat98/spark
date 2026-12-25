import { describe, expect, it } from "vitest";

import {
  type CalendarStatus,
  calendarBlocker,
  calendarSyncLine,
  connectHref,
  onLaptop,
  returnedMessage,
} from "./calendar";
import { getConnection } from "./connection";

const status = (fields: Partial<CalendarStatus>): CalendarStatus => ({
  configured: true,
  state: "connected",
  account: "owner@example.com",
  problem: null,
  last_synced_at: null,
  send_tasks: true,
  calendars: [],
  ...fields,
});

describe("Google Calendar in Settings", () => {
  it("connects only in the laptop's own browser", () => {
    expect(onLaptop("127.0.0.1")).toBe(true);
    expect(onLaptop("localhost")).toBe(true);
    expect(onLaptop("laptop.tail1234.ts.net")).toBe(false);
    expect(connectHref("http://127.0.0.1:5173/settings")).toBe(
      "/api/calendar/connect?return_to=http%3A%2F%2F127.0.0.1%3A5173%2Fsettings",
    );
  });

  it("says how the sync stands, calmly", () => {
    const now = new Date("2026-12-25T10:00:00Z");
    expect(calendarSyncLine(status({}), now)).toBe("Not synced yet");
    expect(calendarSyncLine(status({ last_synced_at: "2026-12-25T09:58:00Z" }), now)).toBe("Synced 2 min ago");
    expect(calendarSyncLine(status({ problem: "Can’t reach Google" }), now)).toBe("Can’t reach Google · will retry");
  });

  it("says how coming back from Google went", () => {
    expect(returnedMessage("connected")).toBe("Google Calendar is connected");
    expect(returnedMessage("no_scope")).toMatch(/calendar box ticked/);
    expect(returnedMessage(null)).toBeNull();
    expect(returnedMessage("something-else")).toBeNull();
  });

  it("waits for the laptop", () => {
    expect(calendarBlocker({ ...getConnection(), laptopReachable: false, signedOut: false })).toBeTruthy();
    expect(calendarBlocker({ ...getConnection(), laptopReachable: true, signedOut: true })).toBe("Sign in to see it");
    expect(calendarBlocker({ ...getConnection(), laptopReachable: true, signedOut: false })).toBeNull();
  });
});
