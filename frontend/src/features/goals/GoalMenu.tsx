/**
 * A goal's ⋯ menu (SCREENS §10.1, §10.4), shared by the Goals list and the goal page (P3-08).
 *
 * - **Pause / Resume:** no reason asked, no guilt copy; a toast "Paused" or "Resumed" with Undo.
 * - **Finish:** the summit drawing and "That's done." in a sheet, no confetti. The sheet has its
 *   own Undo (it covers the toast); closing it leaves a "Finished" toast with Undo. Undo writes
 *   back exactly what Finish changed (D-106).
 * - **Delete** (a draft left alone, follow-up 5): a tombstone, with Undo.
 *
 * - **Colour on the calendar** (P3-14, D-114): one of four, or none, with Undo.
 *
 * All of it is written on the device first, so it works offline and syncs later.
 */

import { useState } from "react";

import { Button } from "../../components/Button";
import { ColourPicker } from "../../components/ColourPicker";
import { Sheet } from "../../components/Sheet";
import { type Colour, isColour } from "../../lib/colours";
import type { SyncRow } from "../../lib/db";
import { type Op, deleteDraftGoal, finishGoal, pauseGoal, resumeGoal, saveGoalColour } from "../../lib/goals";
import { applyOps } from "../../lib/repo";
import { showToast } from "../../lib/toast";
import { type GoalAction, actionsFor, goalState } from "./list";
import { SummitDrawing } from "./Summit";

const LABELS: Record<GoalAction, string> = { pause: "Pause", resume: "Resume", finish: "Finish", delete: "Delete" };

const TOASTS: Record<GoalAction, string> = {
  pause: "Paused",
  resume: "Resumed",
  finish: "Finished",
  delete: "Deleted",
};

const RUN: Record<GoalAction, (goalId: string) => Promise<Op[]>> = {
  pause: (id) => pauseGoal(id),
  resume: (id) => resumeGoal(id),
  finish: (id) => finishGoal(id),
  delete: (id) => deleteDraftGoal(id),
};

function goalColour(goal: SyncRow): Colour | null {
  const colour = (goal.metadata as Record<string, unknown> | null)?.colour;
  return isColour(colour) ? colour : null;
}

/** The ⋯ menu and the finished sheet. Render `element` once; call `open(goal)` from a ⋯ button. */
export function useGoalMenu({ onDeleted }: { onDeleted?: () => void } = {}) {
  const [goal, setGoal] = useState<SyncRow | null>(null);
  const [finished, setFinished] = useState<{ goal: SyncRow; undo: Op[] } | null>(null);

  const toast = (action: GoalAction, undo: Op[]) => showToast(TOASTS[action], () => void applyOps(undo));

  const run = async (target: SyncRow, action: GoalAction) => {
    setGoal(null);
    const undo = await RUN[action](target.id);
    if (action === "delete") onDeleted?.();
    // The finished sheet covers the toast, so it carries its own Undo; the toast follows it.
    if (action === "finish") setFinished({ goal: target, undo });
    else toast(action, undo);
  };

  const colour = async (target: SyncRow, chosen: Colour | null) => {
    setGoal(null);
    const undo = await saveGoalColour(target.id, chosen);
    showToast("Colour changed", () => void applyOps(undo));
  };

  const closeFinished = () => {
    if (finished) toast("finish", finished.undo);
    setFinished(null);
  };

  const undoFinished = () => {
    if (finished) void applyOps(finished.undo);
    setFinished(null);
  };

  const element = (
    <>
      {goal && (
        <Sheet open onClose={() => setGoal(null)} title={String(goal.title)}>
          <ul className="-mt-1" aria-label="Goal actions">
            {actionsFor(goalState(goal)).map((action) => (
              <li key={action} className="border-b border-line last:border-b-0">
                <button
                  type="button"
                  className="type-body flex min-h-[52px] w-full items-center text-left"
                  onClick={() => void run(goal, action)}
                >
                  {LABELS[action]}
                </button>
              </li>
            ))}
          </ul>
          <h3 className="type-meta mb-1 mt-5">Colour on the calendar</h3>
          <ColourPicker label="Colour on the calendar" value={goalColour(goal)} onChange={(chosen) => void colour(goal, chosen)} />
        </Sheet>
      )}
      {finished && (
        <Sheet
          open
          onClose={closeFinished}
          title="That’s done."
          caption={String(finished.goal.title)}
          footer={
            <div className="flex justify-end">
              <Button onClick={undoFinished}>Undo</Button>
            </div>
          }
        >
          <SummitDrawing className="my-4" />
        </Sheet>
      )}
    </>
  );

  return { open: (target: SyncRow) => setGoal(target), element };
}
