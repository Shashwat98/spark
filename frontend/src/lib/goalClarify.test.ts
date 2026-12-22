import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB } from "./db";
import {
  type ClarifyJob,
  type ClarifyTurn,
  NEW_GOAL_TITLE,
  addQuestion,
  answer,
  conversation,
  finishDraft,
  nextStep,
  startDraftGoal,
} from "./goalClarify";
import { goalValid, validate } from "./goals";
import { isDraftGoal } from "./graph";

type Question = Pick<ClarifyTurn, "question" | "asks" | "replies">;
const OPENER: Question = { question: "What would you like to be true in three months?", asks: "outcome", replies: [] };
const HOURS: Question = {
  question: "How much time could you give this each week?",
  asks: "weekly_hours",
  replies: ["3–5 h", "6–8 h", "10 or more"],
};

const doneJob = (known: Partial<NonNullable<ClarifyJob["known"]>>, assumed: string[] = []): ClarifyJob => ({
  job_id: "00000000-0000-4000-8000-000000000001",
  status: "done",
  partial: false,
  done: true,
  turn: null,
  known: {
    outcome: "Play three songs",
    why: null,
    weeks: 13,
    weekly_minutes: 420,
    week_minutes: null,
    area_id: null,
    ...known,
  },
  assumed,
  error: null,
});

beforeEach(async () => {
  const db = getDB();
  await Promise.all([db.nodes.clear(), db.outbox.clear()]);
});

describe("the goal conversation on the device", () => {
  it("starts a draft goal offline, queued for the laptop and kept out of the graph", async () => {
    const goal = await startDraftGoal();

    expect(goal.title).toBe(NEW_GOAL_TITLE);
    expect(isDraftGoal(goal)).toBe(true);
    expect(goalValid(goal.metadata as Record<string, unknown>)).toBe(true);
    expect(await getDB().outbox.count()).toBe(1);
    expect(nextStep(await conversation(goal.id))).toBe("ask");
  });

  it("keeps each question and answer on the draft, so it resumes", async () => {
    const goal = await startDraftGoal();
    await addQuestion(goal.id, OPENER);

    expect(nextStep(await conversation(goal.id))).toBe("answer"); // coming back: the question waits

    await answer(goal.id, "  Play three songs for friends ");
    await addQuestion(goal.id, HOURS);
    await answer(goal.id, ""); // skipped

    const { turns } = await conversation(goal.id);
    expect(turns.map((t) => [t.asks, t.answer])).toEqual([
      ["outcome", "Play three songs for friends"],
      ["weekly_hours", ""],
    ]);
    expect(nextStep({ turns, done: false })).toBe("ask");
  });

  it("asks one question at a time, and at most six", async () => {
    const goal = await startDraftGoal();
    await addQuestion(goal.id, OPENER);
    await expect(addQuestion(goal.id, HOURS)).rejects.toThrow("isn't answered");
    await answer(goal.id, "Run 5 km");
    for (let n = 0; n < 5; n++) {
      await addQuestion(goal.id, { question: "What makes this matter to you?", asks: "why", replies: [] });
      await answer(goal.id, "");
    }
    await expect(addQuestion(goal.id, HOURS)).rejects.toThrow("over");
    await expect(answer(goal.id, "x")).rejects.toThrow("no question waiting");
  });

  it("becomes a whole goal when done, not started, with what was assumed", async () => {
    const goal = await startDraftGoal();
    await addQuestion(goal.id, OPENER);
    await answer(goal.id, "Play three songs");

    const weekTotal = await finishDraft(goal.id, doneJob({ week_minutes: 600 }, ["weeks"]));

    const row = (await getDB().nodes.get(goal.id))!;
    const meta = row.metadata as Record<string, unknown>;
    expect(weekTotal).toBe(600);
    expect(row.title).toBe("Play three songs");
    expect(meta).toMatchObject({ draft: false, outcome: "Play three songs", weeks: 13, weekly_minutes: 420, assumed: ["weeks"] });
    expect((meta.clarify as { done: boolean }).done).toBe(true);
    expect(isDraftGoal(row)).toBe(false);
    expect(nextStep(await conversation(goal.id))).toBe("done");
    // Its plan comes next (P3-05): with no targets yet, validation finds nothing wrong with the goal.
    expect(validate({ goal: row, milestones: [], targets: [], metrics: [], tasks: [] })).toEqual([]);
  });

  it("refuses to finish a conversation that isn't done", async () => {
    const goal = await startDraftGoal();
    await expect(finishDraft(goal.id, { ...doneJob({}), done: false })).rejects.toThrow("isn't done");
  });
});
