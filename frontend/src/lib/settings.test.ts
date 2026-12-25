import { describe, expect, it } from "vitest";

import { draftOf, windowOf } from "./settings";

describe("the free window in Settings (P3-11, D-098d)", () => {
  it("offers D-098d's example, switched off, when nothing's set", () => {
    expect(draftOf(null)).toEqual({
      weekdays: { on: false, start: "18:00", end: "22:00" },
      weekends: { on: false, start: "10:00", end: "18:00" },
    });
    expect(windowOf(draftOf(null))).toBeNull();
  });

  it("round-trips a saved window", () => {
    const window = { weekdays: { start: "19:00", end: "21:30" }, weekends: null };
    expect(windowOf(draftOf(window))).toEqual(window);
  });

  it("refuses an end that isn't after its start, only on a side that's on", () => {
    const draft = draftOf(null);
    expect(windowOf({ ...draft, weekdays: { on: true, start: "22:00", end: "18:00" } })).toBe("invalid");
    expect(windowOf({ ...draft, weekdays: { on: true, start: "18:00", end: "18:00" } })).toBe("invalid");
    expect(windowOf({ ...draft, weekdays: { on: true, start: "", end: "18:00" } })).toBe("invalid");
    expect(windowOf({ ...draft, weekdays: { on: false, start: "22:00", end: "18:00" } })).toBeNull();
  });
});
