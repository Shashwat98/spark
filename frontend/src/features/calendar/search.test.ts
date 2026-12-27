import { describe, expect, it } from "vitest";

import { validateCalendarSearch } from "./search";

describe("the calendar's address", () => {
  it("keeps a real day, the phone's week and a plan, and drops the rest", () => {
    const all = { day: "2026-12-28", view: "week", plan: "g1" };
    expect(validateCalendarSearch({ ...all, other: 1 })).toEqual(all);
    expect(validateCalendarSearch({ day: "2026-13-40", view: "month", plan: "" })).toEqual({});
    expect(validateCalendarSearch({ day: 20261228 })).toEqual({});
  });
});
