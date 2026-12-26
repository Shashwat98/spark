import { describe, expect, it } from "vitest";

import { addDays } from "./dates";
import fixture from "./recurrence.cases.json";
import { type Scheduled, nextOccurrence, normaliseRrule, occurrencesOn, occursOn } from "./recurrence";

// The same cases the backend checks (backend/tests/test_recurrence_cases.py), with dates
// generated from tasks.py `occurs_on`: the phone and the laptop agree on every day.
describe("repeat rules match the laptop's (D-044)", () => {
  it.each(fixture.cases.map((c) => [c.name, c] as const))("%s", (_name, c) => {
    const found: string[] = [];
    for (let day = fixture.from; day <= fixture.to; day = addDays(day, 1)) {
      if (occursOn({ rrule: c.rrule, starts_on: c.starts_on }, day)) found.push(day);
    }
    expect(found).toEqual(c.dates);
  });
});

describe("one-day changes match the laptop's (D-114)", () => {
  it.each(fixture.changed.map((c) => [c.name, c] as const))("%s", (_name, c) => {
    for (const [day, expected] of Object.entries(c.days)) {
      const found = occurrencesOn(c.task as unknown as Scheduled, day).map((o) => [o.original, o.time, o.minutes]);
      expect(found, day).toEqual(expected);
    }
  });
});

describe("occursOn", () => {
  const MWF = { rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", starts_on: "2026-10-19" };

  it("a Mon/Wed/Fri task occurs on those days only", () => {
    const week = ["19", "20", "21", "22", "23", "24", "25", "26"].map((d) => occursOn(MWF, `2026-10-${d}`));
    expect(week).toEqual([true, false, true, false, true, false, false, true]);
  });

  it("nothing before starts_on, and nothing without a rule", () => {
    expect(occursOn({ rrule: "FREQ=DAILY", starts_on: "2026-10-21" }, "2026-10-20")).toBe(false);
    expect(occursOn({ rrule: null, starts_on: "2026-10-21" }, "2026-10-21")).toBe(false);
  });

  it("a rule the laptop would refuse never occurs", () => {
    expect(occursOn({ rrule: "FREQ=HOURLY", starts_on: "2026-10-19" }, "2026-10-19")).toBe(false);
    expect(occursOn({ rrule: "every monday", starts_on: "2026-10-19" }, "2026-10-19")).toBe(false);
  });

  it("finds the next occurrence within a week", () => {
    expect(nextOccurrence(MWF, "2026-10-23")).toBe("2026-10-26");
    expect(nextOccurrence({ rrule: "FREQ=MONTHLY", starts_on: "2026-10-01" }, "2026-10-02")).toBeNull();
  });
});

describe("normaliseRrule (tasks.py normalise_rrule)", () => {
  it("upper-cases and drops the prefix", () => {
    expect(normaliseRrule("rrule:freq=weekly;byday=mo")).toBe("FREQ=WEEKLY;BYDAY=MO");
  });

  it.each([
    ["FREQ=HOURLY", "Tasks repeat daily, weekly, monthly or yearly."],
    ["FREQ=DAILY;BYHOUR=9", "Tasks repeat on days, not at times of day."],
    ["DTSTART:20261019\nRRULE:FREQ=DAILY", "Send the repeat rule without DTSTART; the start date goes in starts_on."],
    ["every monday", "“every monday” isn't a valid repeat rule."],
  ])("refuses %s", (rule, reason) => {
    expect(() => normaliseRrule(rule)).toThrow(reason);
  });
});
