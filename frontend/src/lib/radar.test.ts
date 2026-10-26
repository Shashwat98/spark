import { describe, expect, it } from "vitest";

import type { ConnectionState } from "./connection";
import { type RadarStatus, radarBlocker, radarLine, radarNote } from "./radar";

function status(fields: Partial<RadarStatus>): RadarStatus {
  return {
    last_run_at: null,
    trigger: null,
    papers_new: null,
    queries: null,
    semantic_scholar: null,
    new_matches: 0,
    running: false,
    has_queries: true,
    ...fields,
  };
}

const online: ConnectionState = { laptopReachable: true, pending: 0, syncing: false, aiJobs: 0, problem: null };

describe("the research radar in Settings (P2-13)", () => {
  const now = new Date("2026-10-26T12:00:00Z");

  it("says when it last looked and what it found", () => {
    expect(radarLine(status({ has_queries: false }), now)).toBe(
      "Spark looks for papers once your ideas have research forms.",
    );
    expect(radarLine(status({}), now)).toBe("Not checked yet. Spark checks each night.");
    expect(radarLine(status({ running: true }), now)).toBe("Checking arXiv and Semantic Scholar…");
    expect(
      radarLine(status({ last_run_at: "2026-10-26T03:10:00Z", trigger: "nightly", papers_new: 4, new_matches: 1 }), now),
    ).toBe("Checked overnight · 4 new papers · 1 new match");
    expect(radarLine(status({ last_run_at: "2026-10-26T10:00:00Z", trigger: "manual", papers_new: 1 }), now)).toBe(
      "Checked 2 h ago · 1 new paper",
    );
  });

  it("notes when Semantic Scholar was left out", () => {
    expect(radarNote(status({ semantic_scholar: "rate_limited" }))).toBe(
      "Semantic Scholar was busy, so only arXiv was checked.",
    );
    expect(radarNote(status({ semantic_scholar: "ok" }))).toBeNull();
  });

  it("can't run offline, signed out, or without research forms", () => {
    expect(radarBlocker({ ...online, laptopReachable: false }, undefined)).toBe("Needs the laptop");
    expect(radarBlocker({ ...online, signedOut: true }, undefined)).toBe("Sign in to check");
    expect(radarBlocker(online, status({ has_queries: false }))).toBe("No research forms yet");
    expect(radarBlocker(online, status({}))).toBeNull();
  });
});
