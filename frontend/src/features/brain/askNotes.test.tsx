import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type { ConnectionState } from "../../lib/connection";
import { type ChatJob, answerStage, isWaiting } from "../../lib/askNotes";
import { AskNotesPanel } from "./AskNotes";

const job = (patch: Partial<ChatJob>): ChatJob => ({
  job_id: "j1",
  status: "queued",
  question: "Why do ion drives wear?",
  answer: "",
  partial: true,
  grounded: null,
  citations: [],
  sources: [],
  error: null,
  ...patch,
});

const BASE: ConnectionState = { laptopReachable: true, pending: 0, syncing: false, aiJobs: 0, problem: null };

function render(patch: Partial<ConnectionState>): string {
  return renderToStaticMarkup(
    <QueryClientProvider client={new QueryClient()}>
      <AskNotesPanel connection={{ ...BASE, ...patch }} />
    </QueryClientProvider>,
  );
}

describe("where an answer is (P2-10)", () => {
  it.each([
    [undefined, "waiting"],
    [job({ status: "queued" }), "waiting"],
    [job({ status: "running" }), "reading"],
    [job({ status: "running", answer: "Their grids" }), "writing"],
    [job({ status: "done", answer: "Their grids erode [1].", partial: false }), "done"],
    [job({ status: "parked" }), "problem"],
    [job({ status: "failed" }), "problem"],
  ] as const)("%# → %s", (state, stage) => {
    expect(answerStage(state)).toBe(stage);
  });

  it("keeps polling only while the job is queued or running", () => {
    expect([isWaiting(job({ status: "queued" })), isWaiting(job({ status: "running" }))]).toEqual([true, true]);
    expect([isWaiting(job({ status: "done" })), isWaiting(undefined)]).toEqual([false, false]);
  });
});

describe("the Ask your notes panel", () => {
  it("offline, it says it's there when the laptop is on, and Ask waits", () => {
    const html = render({ laptopReachable: false });
    expect(html).toContain("Available when your laptop is on.");
    expect(html).toMatch(/<button[^>]*type="submit"[^>]*disabled[^>]*>Ask</);
  });

  it("with the laptop's AI off, it says so", () => {
    expect(render({ aiAvailable: false })).toContain("AI is off on the laptop.");
  });

  it("with the laptop and its AI on, the question has a label and nothing is in the way", () => {
    const html = render({ aiAvailable: true });
    expect(html).toContain("Your question");
    expect(html).not.toContain("Available when your laptop is on.");
  });
});
