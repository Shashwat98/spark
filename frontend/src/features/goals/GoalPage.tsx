/**
 * The goal page (P3-08): what `/goals/$goalId` shows once the plan has started; before Start
 * the same address is the plan screen (P3-07), so links from Today and Brain keep working
 * (the owner's choice, D-106). Not designed: composed from the plan screen's parts and flagged
 * in DESIGN_REVIEW.
 *
 * 1. The outcome as the title, "Area · duration · months", and ⋯ (Pause / Resume, Finish).
 *    A paused or finished goal says so in one quiet line.
 * 2. Why it matters, when the conversation or the person gave a reason.
 * 3. **This week** (`--surface`): "Week 2 of 13", SCREENS §10.4's "{planned} h planned · about
 *    {done} h done", a bar (outline: planned; ink: done) and "3 of 5 this week" (P3-03's
 *    `weekStats`, offline); with no day counted (paused all week) only the caption shows.
 *    **Adjust this week** opens Weekly adjust (P3-09, `AdjustPage`) until the goal is finished.
 * 4. Milestones with their months, every week, and the first week's actions (`PlanSections`,
 *    solid; a done one-off says "done"; an action with a time leads with it, P3-13).
 * 5. "See it in Brain" (`/brain?node=`), while the goal isn't finished (Brain hides finished ones).
 */

import { Link, useNavigate } from "@tanstack/react-router";

import { Button, IconButton } from "../../components/Button";
import { ScreenHeader } from "../../components/ScreenHeader";
import type { SyncRow } from "../../lib/db";
import type { Plan } from "../../lib/goals";
import type { WeekStats } from "../../lib/goalStats";
import { useGoalMenu } from "./GoalMenu";
import { metaOf, proposalOf } from "./guide";
import { actionsFor, finishedLine, goalState } from "./list";
import { taskSlots, weekWords } from "./plan";
import { PlanSections } from "./PlanSections";

interface GoalPageProps {
  goal: SyncRow;
  plan: Plan;
  stats: WeekStats;
  caption: string;
  /** The dev `?state=empty`: no lines. */
  empty?: boolean;
}

export function GoalPage({ goal, plan, stats, caption, empty = false }: GoalPageProps) {
  const navigate = useNavigate();
  const menu = useGoalMenu({ onDeleted: () => void navigate({ to: "/goals" }) });
  const meta = metaOf(goal);
  const state = goalState(goal);
  const paused = state === "paused";
  const finished = state === "finished";
  const parts = empty ? { milestones: [], weekly: [], once: [] } : proposalOf(plan);
  const words = weekWords(stats, paused);
  const why = typeof meta.why === "string" && meta.why.trim() ? meta.why.trim() : null;
  const outcome = typeof meta.outcome === "string" && meta.outcome.trim() !== String(goal.title) ? meta.outcome : null;
  const doneTasks = new Set((plan.tasks ?? []).filter((t) => t.status === "done").map((t) => t.id));
  const week =
    stats.week_number === null
      ? null
      : stats.week_number <= stats.weeks
        ? `Week ${stats.week_number} of ${stats.weeks}`
        : `Week ${stats.week_number}`;

  return (
    <>
      <ScreenHeader
        title={String(goal.title)}
        meta={caption}
        back={{ to: "/goals", label: "Goals" }}
        actions={
          actionsFor(state).length > 0 ? (
            <IconButton icon="more" label="Goal actions" onClick={() => menu.open(goal)} />
          ) : undefined
        }
      />

      {(paused || finished) && (
        <p className="type-body-s -mt-3 mb-5 text-ink-muted">
          {paused ? "Paused. Resume it whenever you like." : `${finishedLine(meta.finished_at)}. That’s done.`}
        </p>
      )}

      {(outcome || why) && (
        <section aria-label="Why it matters" className="mb-7 flex flex-col gap-2">
          {outcome && <p className="type-body text-ink">{outcome}</p>}
          {why && (
            <>
              <h2 className="type-meta">Why it matters</h2>
              <p className="type-body text-ink">{why}</p>
            </>
          )}
        </section>
      )}

      {!finished && (
        <section aria-label="This week" className="mb-7 rounded-l bg-surface px-4 py-4">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3">
            <h2 className="type-body text-ink">This week</h2>
            {week && <p className="type-body-s text-ink">{week}</p>}
          </div>
          {stats.days > 0 && (
            <>
              <p className="type-body-s mt-1 text-ink">{words.figures}</p>
              <div
                className="mt-3 h-[10px] overflow-hidden rounded-full border border-line-strong"
                role="meter"
                aria-label="Hours done of the hours planned this week"
                aria-valuemin={0}
                aria-valuemax={stats.planned_minutes}
                aria-valuenow={Math.min(stats.done_minutes, stats.planned_minutes)}
              >
                <div className="h-full rounded-full bg-ink" style={{ width: `${words.fill * 100}%` }} />
              </div>
            </>
          )}
          <p className="type-caption mt-2">{words.caption}</p>
          {!finished && (
            <div className="mt-4">
              <Button onClick={() => void navigate({ to: "/goals/$goalId/adjust", params: { goalId: goal.id } })}>
                Adjust this week
              </Button>
            </div>
          )}
        </section>
      )}

      <PlanSections
        milestones={parts.milestones}
        weekly={parts.weekly}
        once={parts.once}
        metrics={plan.metrics}
        proposal={false}
        started
        onceLabel="First week’s actions"
        doneTaskIds={doneTasks}
        slots={taskSlots(plan)}
      />

      {!finished && (
        <p className="mt-6 pb-6">
          <Link
            to="/brain"
            search={{ node: goal.id }}
            className="type-body inline-flex min-h-tap items-center underline underline-offset-4"
          >
            See it in Brain
          </Link>
        </p>
      )}

      {menu.element}
    </>
  );
}
