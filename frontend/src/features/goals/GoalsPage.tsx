/**
 * Goals (P3-08, SCREENS §10.1): every goal with a one-line weekly status, plus **+ New goal**.
 *
 * - A running goal's line is P3-03's status line, "Week 2 of 13 · 3 of 5 this week"
 *   (`weekStats(...).line`, from Dexie, so it works offline and matches the laptop's numbers).
 * - A draft reads "Still talking it through" and opens the guide again; anything else opens
 *   `/goals/$goalId` (the plan before Start, the goal page after it, D-106).
 * - ⋯ (`useGoalMenu`): Pause / Resume and Finish for a started goal, Delete for a draft.
 * - Finished goals sit under a quiet "Finished" heading, "Finished in March" (D-106).
 */

import { Link, useNavigate } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";

import { useDevState } from "../../app/devState";
import { Button, IconButton } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { Icon } from "../../components/icons";
import { ScreenHeader } from "../../components/ScreenHeader";
import { dayKey, startOfWeek } from "../../lib/dates";
import { type SyncRow, getDB } from "../../lib/db";
import { startDraftGoal } from "../../lib/goalClarify";
import { weekStats } from "../../lib/goalStats";
import { useGoalMenu } from "./GoalMenu";
import { actionsFor, goalLine, goalState, groupGoals, opensGuide } from "./list";

export function GoalsPage() {
  const navigate = useNavigate();
  const dev = useDevState();
  const today = dayKey();
  const live = useLiveQuery(async () => {
    const goals = await getDB().nodes.where("type").equals("goal").toArray();
    const groups = groupGoals(goals);
    const week = startOfWeek(today);
    const lines = new Map<string, string>();
    for (const goal of groups.current) {
      const status = goalState(goal) === "running" ? (await weekStats(goal.id, week)).line : null;
      lines.set(goal.id, goalLine(goal, status));
    }
    for (const goal of groups.finished) lines.set(goal.id, goalLine(goal, null));
    return { ...groups, lines };
  }, [today]);
  const data = dev === "empty" && live ? { current: [], finished: [], lines: live.lines } : live;
  const menu = useGoalMenu();

  const newGoal = async () => {
    const goal = await startDraftGoal();
    await navigate({ to: "/goals/$goalId/guide", params: { goalId: goal.id } });
  };

  const add = (
    <Button variant="primary" onClick={() => void newGoal()}>
      + New goal
    </Button>
  );
  const any = !!data && data.current.length + data.finished.length > 0;

  const row = (goal: SyncRow) => (
    <GoalRow key={goal.id} goal={goal} line={data!.lines.get(goal.id) ?? ""} onMenu={() => menu.open(goal)} />
  );

  return (
    <>
      <ScreenHeader title="Goals" back={{ to: "/more", label: "More" }} actions={any ? add : undefined} />
      {data === undefined ? null : !any ? (
        <EmptyState
          illustration="sapling"
          title="Nothing planned yet."
          body="Turn a goal into a week that fits, then adjust it kindly as you go."
          action={add}
        />
      ) : (
        <div className="flex flex-col gap-7">
          {data.current.length > 0 && <ul aria-label="Goals">{data.current.map(row)}</ul>}
          {data.finished.length > 0 && (
            <section aria-label="Finished" className="flex flex-col gap-1">
              <h2 className="type-meta">Finished</h2>
              <ul>{data.finished.map(row)}</ul>
            </section>
          )}
        </div>
      )}
      {menu.element}
    </>
  );
}

/** A list row (as `ListRow`) whose body opens the goal, with a ⋯ button beside it when it has actions. */
function GoalRow({ goal, line, onMenu }: { goal: SyncRow; line: string; onMenu: () => void }) {
  const hasMenu = actionsFor(goalState(goal)).length > 0;
  const title = String(goal.title);
  return (
    <li className="flex items-center gap-1 border-b border-line last:border-b-0">
      <Link
        to={opensGuide(goal) ? "/goals/$goalId/guide" : "/goals/$goalId"}
        params={{ goalId: goal.id }}
        className="flex min-h-[52px] min-w-0 flex-1 items-center gap-3 rounded-s py-2 text-left"
      >
        <span className="min-w-0 flex-1">
          <span className="type-body block">{title}</span>
          <span className="type-caption block">{line}</span>
        </span>
        {!hasMenu && <Icon name="chevron" size={20} className="shrink-0 text-ink-muted" />}
      </Link>
      {hasMenu && <IconButton icon="more" label={`More for ${title}`} onClick={onMenu} />}
    </li>
  );
}
