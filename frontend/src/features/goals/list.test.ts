import { describe, expect, it } from "vitest";

import type { SyncRow } from "../../lib/db";
import { actionsFor, finishedLine, goalLine, goalState, groupGoals, opensGuide } from "./list";

let n = 0;
const goal = (metadata: Record<string, unknown>, fields: Record<string, unknown> = {}): SyncRow =>
  ({
    id: `g${++n}`,
    type: "goal",
    title: `Goal ${n}`,
    status: "active",
    created_at: `2026-12-${String(n).padStart(2, "0")}T08:00:00.000Z`,
    updated_at: "2026-12-20T08:00:00.000Z",
    deleted_at: null,
    origin_device: "phone",
    metadata,
    ...fields,
  }) as SyncRow;

const whole = { outcome: "Run 5 km", weeks: 13, weekly_minutes: 240 };
const running = () => goal({ ...whole, starts_on: "2026-12-14" });
const paused = () => goal({ ...whole, starts_on: "2026-12-14", paused_at: "2026-12-18T10:00:00.000Z" });
const finished = (at = "2027-03-10T10:00:00.000Z") =>
  goal({ ...whole, starts_on: "2026-12-14", finished_at: at }, { status: "archived" });

describe("a goal's state", () => {
  it("tells the five states apart", () => {
    expect(goalState(goal({ draft: true }))).toBe("draft");
    expect(goalState(goal(whole))).toBe("unstarted");
    expect(goalState(running())).toBe("running");
    expect(goalState(paused())).toBe("paused");
    expect(goalState(finished())).toBe("finished");
  });

  it("offers Pause or Resume and Finish once started, Delete for a draft, nothing otherwise", () => {
    expect(actionsFor("running")).toEqual(["pause", "finish"]);
    expect(actionsFor("paused")).toEqual(["resume", "finish"]);
    expect(actionsFor("draft")).toEqual(["delete"]);
    expect(actionsFor("unstarted")).toEqual([]);
    expect(actionsFor("finished")).toEqual([]);
  });

  it("opens the guide only for a draft", () => {
    expect(opensGuide(goal({ draft: true }))).toBe(true);
    expect(opensGuide(goal(whole))).toBe(false);
    expect(opensGuide(running())).toBe(false);
  });
});

describe("the line under a goal", () => {
  it("is P3-03's status line for a running goal", () => {
    expect(goalLine(running(), "Week 2 of 13 · 3 of 5 this week")).toBe("Week 2 of 13 · 3 of 5 this week");
    expect(goalLine(running(), null)).toBe("Under way");
  });

  it("says plainly where the others are, without guilt", () => {
    expect(goalLine(goal({ draft: true }), null)).toBe("Still talking it through");
    expect(goalLine(goal(whole), null)).toBe("Plan not started");
    expect(goalLine(paused(), "Week 2 of 13 · 1 of 5 this week")).toBe("Paused");
    expect(goalLine(finished("2027-03-10T10:00:00.000Z"), null)).toBe("Finished in March");
  });

  it("reads a finish's month in local time, and copes without one", () => {
    const local = new Date(2027, 0, 31, 23, 30).toISOString();
    expect(finishedLine(local)).toBe("Finished in January");
    expect(finishedLine(undefined)).toBe("Finished");
    expect(finishedLine("not a date")).toBe("Finished");
  });
});

describe("the list's groups", () => {
  it("puts finished goals apart, newest first, and leaves out deleted and otherwise archived ones", () => {
    const a = running();
    const b = goal({ draft: true });
    const c = paused();
    const older = finished("2027-02-01T10:00:00.000Z");
    const newer = finished("2027-03-01T10:00:00.000Z");
    const gone = goal(whole, { deleted_at: "2026-12-20T09:00:00.000Z" });
    const archived = goal(whole, { status: "archived" });

    const groups = groupGoals([c, newer, archived, b, older, gone, a]);

    expect(groups.current.map((g) => g.id)).toEqual([a.id, b.id, c.id]);
    expect(groups.finished.map((g) => g.id)).toEqual([newer.id, older.id]);
  });
});
