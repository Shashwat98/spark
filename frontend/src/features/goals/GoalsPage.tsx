/**
 * Goals (SCREENS §10.1), as far as P3-06 needs it: + New goal, and the goals still being
 * planned so a conversation can be picked up again. P3-08 builds the real list (weekly status
 * lines, pause and finish); until then this is composed from list rows and flagged for review.
 */

import { useNavigate } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";

import { useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { List, ListRow } from "../../components/ListRow";
import { ScreenHeader } from "../../components/ScreenHeader";
import { getDB } from "../../lib/db";
import { startDraftGoal } from "../../lib/goalClarify";
import { isDraft, metaOf } from "./guide";

export function GoalsPage() {
  const navigate = useNavigate();
  const dev = useDevState();
  const live = useLiveQuery(
    () =>
      getDB()
        .nodes.where("type")
        .equals("goal")
        .filter((g) => !g.deleted_at && g.status !== "archived")
        .sortBy("created_at"),
    [],
  );
  const goals = dev === "empty" && live ? [] : live;

  const newGoal = async () => {
    const goal = await startDraftGoal();
    await navigate({ to: "/goals/$goalId/guide", params: { goalId: goal.id } });
  };

  const add = (
    <Button variant="primary" onClick={() => void newGoal()}>
      + New goal
    </Button>
  );

  return (
    <>
      <ScreenHeader title="Goals" back={{ to: "/more", label: "More" }} actions={goals?.length ? add : undefined} />
      {goals === undefined ? null : goals.length === 0 ? (
        <EmptyState
          illustration="sapling"
          title="Nothing planned yet."
          body="Turn a goal into a week that fits, then adjust it kindly as you go."
          action={add}
        />
      ) : (
        <List label="Goals">
          {goals.map((goal) => {
            const started = metaOf(goal).starts_on != null;
            return (
              <ListRow
                key={goal.id}
                title={String(goal.title)}
                meta={isDraft(goal) ? "Still talking it through" : started ? "Under way" : "Plan not started"}
                to={started ? "/goals/$goalId" : "/goals/$goalId/guide"}
                params={{ goalId: goal.id }}
              />
            );
          })}
        </List>
      )}
    </>
  );
}
