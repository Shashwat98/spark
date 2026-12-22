import { describe, expect, it } from "vitest";

import { answered, isWaiting, rememberJob, rememberedJob, unanswered } from "./goalAdjust";

describe("weekly adjust's jobs", () => {
  it("are remembered per goal and week, or per goal and hours free", () => {
    const store = new Map<string, string>();
    const storage = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    rememberJob("note", "g1", "2027-01-04", "job-1", storage);
    rememberJob("lighten", "g1", 180, "job-2", storage);
    expect(rememberedJob("note", "g1", "2027-01-04", storage)).toBe("job-1");
    expect(rememberedJob("note", "g1", "2027-01-11", storage)).toBeNull();
    expect(rememberedJob("lighten", "g1", 180, storage)).toBe("job-2");
    expect(rememberedJob("lighten", "g2", 180, storage)).toBeNull();
  });

  it("wait, answer, or don't", () => {
    expect(isWaiting(undefined)).toBe(true);
    expect(isWaiting({ status: "queued" })).toBe(true);
    expect(answered({ status: "done" })).toBe(true);
    expect(answered({ status: "done", skipped: "finished" })).toBe(false);
    expect(unanswered({ status: "failed" })).toBe(true);
  });
});
