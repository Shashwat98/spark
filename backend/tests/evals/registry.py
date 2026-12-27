"""Every task with an eval set, by name."""

from tests.evals import goal_tasks, tasks
from tests.evals.harness import Task

GOAL_TASKS: dict[str, goal_tasks.GoalTask] = {
    t.name: t
    for t in (
        goal_tasks.GoalClarifyTask(),
        goal_tasks.PlanGoalTask(),
        goal_tasks.AdjustNoteTask(),
        goal_tasks.LightenWeekTask(),
    )
}
TASKS: dict[str, Task] = {**tasks.TASKS, **GOAL_TASKS}
