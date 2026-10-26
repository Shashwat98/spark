import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { SparkDB } from "./db";
import { create } from "./repo";
import { editResearchForm, isSparks, researchFormOf } from "./researchForm";

let db: SparkDB;
let n = 0;

beforeEach(async () => {
  db = new SparkDB(`research-form-${++n}`);
  await db.open();
});

afterEach(async () => {
  db.close();
  await db.delete();
});

const sparks = {
  core_question: "Can a solar sail carry an ion thruster?",
  terms: ["solar sail", "ion thruster"],
  subfields: ["spacecraft propulsion"],
  queries: ["solar sail ion thruster hybrid"],
  written_by: "spark",
  prompt: "research_form v1",
  model: "qwen3.5:4b",
};

describe("research forms on the device (P2-12)", () => {
  it("reads Spark's form from the synced metadata", async () => {
    const idea = await create("nodes", { type: "idea", title: "Sail", metadata: { processed: true, research_form: sparks } }, db);
    const form = researchFormOf(idea);
    expect(form?.core_question).toBe(sparks.core_question);
    expect(form && isSparks(form)).toBe(true);
    expect(researchFormOf(await create("nodes", { type: "idea", title: "Bare", metadata: {} }, db))).toBeNull();
  });

  it("an edit is the person's, saved offline and queued with the rest of the metadata", async () => {
    const idea = await create("nodes", { type: "idea", title: "Sail", metadata: { processed: true, research_form: sparks } }, db);

    const saved = await editResearchForm(
      idea.id,
      {
        core_question: "  Can a sail raise its orbit with an ion engine? ",
        terms: ["solar sail", " Solar sail", "orbit raising", ""],
        subfields: ["astrodynamics"],
        queries: ["sail orbit raising ion engine"],
      },
      db,
    );

    const form = researchFormOf(saved);
    expect(form).toMatchObject({
      core_question: "Can a sail raise its orbit with an ion engine?",
      terms: ["solar sail", "orbit raising"],
      written_by: "you",
    });
    expect(form?.model).toBeUndefined();
    expect((saved.metadata as Record<string, unknown>).processed).toBe(true);
    const queued = (await db.outbox.toArray()).filter((e) => e.row_id === idea.id);
    expect(queued).toHaveLength(1);
    expect(researchFormOf(queued[0]?.row)?.written_by).toBe("you");
  });
});
