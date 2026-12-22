/**
 * The plan (SCREENS §10.3): step 4 of the guide. P3-06 shows it read-only so the guide has
 * somewhere to land: caption, the outcome as the title, then the milestones, every week and
 * this week's actions (dashed while it's a proposal).
 * TODO(phase-3): P3-07 adds the Fits your week panel, editing, Write a plan yourself and
 * Start this plan here.
 */

import { useParams } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";

import { ScreenHeader } from "../../components/ScreenHeader";
import { getDB } from "../../lib/db";
import { loadPlan } from "../../lib/goals";
import { hasProposal, isDraft, metaOf, proposalOf } from "./guide";
import { PlanSections } from "./PlanSections";

export function GoalPlanPage() {
  const { goalId } = useParams({ from: "/goals/$goalId" });
  const data = useLiveQuery(async () => {
    const goal = await getDB().nodes.get(goalId);
    if (!goal || goal.deleted_at || goal.type !== "goal") return null;
    return { goal, plan: isDraft(goal) ? undefined : await loadPlan(goalId) };
  }, [goalId]);

  if (data === undefined) return null;
  if (data === null) {
    return (
      <>
        <ScreenHeader title="Goal" back={{ to: "/goals", label: "Goals" }} />
        <p className="type-body">This goal isn’t on this phone.</p>
      </>
    );
  }
  const { goal, plan } = data;
  const meta = metaOf(goal);
  const weeks = Number(meta.weeks ?? 0);
  const caption = weeks ? `${weeks} weeks · about ${Math.round(weeks / 4.35)} months` : undefined;
  const parts = plan && hasProposal(plan) ? proposalOf(plan) : null;
  const started = meta.starts_on != null;

  return (
    <>
      <ScreenHeader title={String(goal.title)} meta={caption} back={{ to: "/goals", label: "Goals" }} />
      {parts ? (
        <PlanSections
          milestones={parts.milestones}
          weekly={parts.weekly}
          once={parts.once}
          metrics={plan?.metrics}
          proposal={!started}
        />
      ) : (
        <p className="type-body text-ink-muted">Nothing planned yet.</p>
      )}
    </>
  );
}
