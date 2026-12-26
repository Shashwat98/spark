/**
 * The plan (P3-07, SCREENS §10.3): step 4 of the guide, and where **Write a plan yourself**
 * lands (§10.2).
 *
 * 1. Caption "Area · duration · months", then the outcome as the title.
 * 2. **Fits your week**: P3-03's numbers (`goalFit`, offline), a 10 px bar (outline: hours
 *    available; ink: hours planned) and the slack caption. Over budget, the fill reaches the
 *    end and Spark offers [Trim it], which needs the laptop. Never red. A line about all goals
 *    together shows only when they pass the week total (D-094).
 *    **Give these times in my week** (P3-13, D-113): on, each action shows the time Spark found
 *    in the free window; what has none says so. **See it in your week** shows them on the
 *    calendar, dashed (P3-14). Without a free window, a line leads to Settings.
 * 3–5. Milestones, every week and this week's actions (`PlanSections`). Before Start they're
 *    editable: tap a line for its sheet, or add one. A proposal's panels are dashed accent;
 *    lines written by hand are the person's own, so their panels are plain.
 *
 * Footer: **Change something** goes back to the guide with "What would you change?" asked;
 * **Start this plan** starts it on the device (offline) and says "Plan started". A draft
 * goal (the conversation never finished) first asks for its outcome, weeks and hours.
 *
 * Once the plan has started, this address shows the goal page instead (P3-08, D-106).
 */

import { Link, useNavigate, useParams } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { useState } from "react";

import { useConnection, useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip } from "../../components/Chip";
import { TextField } from "../../components/Input";
import { ScreenHeader } from "../../components/ScreenHeader";
import { Sheet } from "../../components/Sheet";
import { Stepper } from "../../components/Stepper";
import { Switch } from "../../components/Switch";
import { aiUnavailableReason } from "../../lib/connection";
import { dayKey, startOfWeek } from "../../lib/dates";
import { getDB } from "../../lib/db";
import { askPlan, usePlanRequest } from "../../lib/goalPlan";
import { type GoalFields, type Row, loadPlan, removePlanLine, restoreLine, saveGiveTimes, saveGoalFields, startGoal } from "../../lib/goals";
import { planSlots } from "../../lib/goalSlots";
import { goalFit, weekStats } from "../../lib/goalStats";
import { NEW_GOAL_TITLE } from "../../lib/goalClarify";
import { Refused, Unreachable } from "../../lib/http";
import { showToast } from "../../lib/toast";
import { isDraft, metaOf, proposalOf, writePassed } from "./guide";
import { type LineKind, firstSlotDay, fitWords, monthsOf, slotsNote, taskSlots } from "./plan";
import { GoalPage } from "./GoalPage";
import { PlanLineSheet } from "./PlanLineSheet";
import { PlanSections } from "./PlanSections";

const DEFAULT_WEEKS = 13; // the conversation's defaults (D-102)
const DEFAULT_HOURS = 4;

function caption(area: string | null, weeks: number, from: string): string {
  const months = monthsOf(from, weeks);
  const span = months.length > 1 ? `${months[0]!.label}–${months[months.length - 1]!.label}` : (months[0]?.label ?? "");
  return [area, weeks ? `${weeks} weeks` : null, span || null].filter(Boolean).join(" · ");
}

export function GoalPlanPage() {
  const { goalId } = useParams({ from: "/goals/$goalId" });
  const navigate = useNavigate();
  const dev = useDevState();
  const away = aiUnavailableReason(useConnection());
  const today = dayKey();
  const data = useLiveQuery(async () => {
    const db = getDB();
    const goal = await db.nodes.get(goalId);
    if (!goal || goal.deleted_at || goal.type !== "goal") return null;
    const area = goal.area_id ? await db.areas.get(goal.area_id as string) : undefined;
    if (isDraft(goal)) return { goal, area: null, plan: undefined, fit: undefined, stats: undefined, placed: undefined };
    const week = startOfWeek(today);
    const [plan, fit, stats] = await Promise.all([
      loadPlan(goalId),
      goalFit(goalId, week),
      metaOf(goal).starts_on != null ? weekStats(goalId, week) : undefined,
    ]);
    const placed = metaOf(goal).starts_on == null ? await planSlots(plan) : undefined;
    return { goal, area: area && !area.deleted_at ? String(area.name) : null, plan, fit, stats, placed };
  }, [goalId, today]);

  const [editing, setEditing] = useState<Row | null>(null);
  const [adding, setAdding] = useState<LineKind | null>(null);
  const [goalSheet, setGoalSheet] = useState(false);
  const [trimJobId, setTrimJobId] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [trimProblem, setTrimProblem] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const trim = usePlanRequest(data?.goal ?? undefined, trimJobId);

  if (data === undefined) return null;
  if (data === null) {
    return (
      <>
        <ScreenHeader title="Goal" back={{ to: "/goals", label: "Goals" }} />
        <p className="type-body">This goal isn’t on this phone.</p>
      </>
    );
  }

  const { goal, area, plan, fit, stats, placed } = data;
  const meta = metaOf(goal);
  const started = meta.starts_on != null;
  const weeks = Number(meta.weeks ?? 0);
  const from = String(meta.starts_on ?? today);
  const months = monthsOf(from, weeks || DEFAULT_WEEKS);
  const back = { to: "/goals" as const, label: "Goals" };

  // A draft: the conversation didn't finish, so the goal itself comes first.
  if (isDraft(goal) || !plan || !fit) {
    return (
      <>
        <ScreenHeader title="Write a plan yourself" back={back} />
        <GoalForm goalId={goalId} goal={goal} />
      </>
    );
  }

  // Once started, the same address is the goal page (P3-08, D-106).
  if (started) {
    if (!stats) return null;
    return <GoalPage goal={goal} plan={plan} stats={stats} caption={caption(area, weeks, from)} empty={dev === "empty"} />;
  }

  const parts = dev === "empty" ? { milestones: [], weekly: [], once: [] } : proposalOf(plan);
  const lines = [...parts.milestones, ...parts.weekly, ...parts.once];
  const proposal = lines.some((l) => l.status === "suggested");
  const words = fitWords(fit);
  const slots = placed?.on ? { ...taskSlots(plan), ...placed.slots } : taskSlots(plan);
  const note = placed && dev !== "empty" ? slotsNote(placed) : null;
  const trimShown = trimProblem ?? (trim.failed || dev === "error" ? "Spark couldn’t trim it just now." : null);
  const firstSlot = placed ? firstSlotDay(placed.slots, today) : null;
  const canStart = parts.weekly.length + parts.once.length > 0 && !starting;

  const askTrim = () => {
    setTrimProblem(null);
    setTrimJobId(null);
    askPlan(goalId, { trim: true }).then(
      (job) => setTrimJobId(job.job_id),
      (e: unknown) => {
        if (!(e instanceof Unreachable)) setTrimProblem(e instanceof Refused ? e.message : "Spark couldn’t trim it just now.");
      },
    );
  };

  const changeSomething = () => {
    writePassed(goalId, "milestones"); // the guide opens at step 3, with the plan in view
    void navigate({ to: "/goals/$goalId/guide", params: { goalId }, search: { change: true } });
  };

  const start = async () => {
    setStarting(true);
    setProblem(null);
    try {
      await startGoal(goalId);
      showToast("Plan started");
    } catch {
      setProblem("Something in this plan needs a look before it can start.");
    } finally {
      setStarting(false);
    }
  };

  const remove = async (line: Row) => {
    setEditing(null);
    await removePlanLine(goalId, line.id);
    showToast(`Removed “${String(line.title)}”`, () => void restoreLine(line.id));
  };

  return (
    <>
      <ScreenHeader title={String(goal.title)} meta={caption(area, weeks, from)} back={back} />

      <div className="-mt-3 mb-5">
        <Button variant="ghost" className="-ml-3" onClick={() => setGoalSheet(true)}>
          Change the goal or its hours
        </Button>
      </div>

      <section aria-label="Fits your week" className="mb-7 rounded-l bg-surface px-4 py-4">
        <div className="flex flex-wrap items-baseline justify-between gap-x-3">
          <h2 className="type-body text-ink">Fits your week</h2>
          <p className="type-body-s text-ink">{words.figures}</p>
        </div>
        <div
          className="mt-3 h-[10px] overflow-hidden rounded-full border border-line-strong"
          role="meter"
          aria-label="Hours planned of the hours you have"
          aria-valuemin={0}
          aria-valuemax={fit.goal_minutes}
          aria-valuenow={Math.min(fit.planned_minutes, fit.goal_minutes)}
        >
          <div className="h-full rounded-full bg-ink" style={{ width: `${words.fill * 100}%` }} />
        </div>
        {words.over ? (
          <div className="mt-3 flex flex-col items-start gap-3">
            <p className="type-body-s text-accent">{words.caption}</p>
            {trim.waiting ? (
              <p className="type-companion" aria-label="Spark is trimming the plan">
                …
              </p>
            ) : (
              <Chip suggested disabled={Boolean(away)} onClick={askTrim}>
                Trim it
              </Chip>
            )}
            {away && !trim.waiting && <p className="type-caption">{away}</p>}
            {trimShown && !trim.waiting && <p className="type-caption">{trimShown}</p>}
          </div>
        ) : (
          <p className="type-caption mt-2">
            {words.over ? words.caption.replace(" Want me to trim it?", "") : words.caption}
          </p>
        )}
        {words.allGoals && <p className="type-caption mt-2">{words.allGoals}</p>}
      </section>

      {placed && (
        <section aria-label="Times in your week" className="mb-5">
          <Switch
            label="Give these times in my week"
            checked={placed.on}
            onChange={(on) => void saveGiveTimes(goalId, on)}
          />
          {note && <p className="type-caption">{note.text}</p>}
          {note?.settings && (
            <Link to="/settings" hash="settings-Goals" className="type-body-s inline-flex min-h-tap items-center underline underline-offset-4">
              Set it in Settings
            </Link>
          )}
          {placed.on && dev !== "empty" && Object.keys(placed.slots).length > 0 && (
            <Link
              to="/calendar"
              search={{ plan: goalId, ...(firstSlot ? { day: firstSlot } : {}) }}
              className="type-body-s inline-flex min-h-tap items-center underline underline-offset-4"
            >
              See it in your week
            </Link>
          )}
        </section>
      )}

      <PlanSections
        milestones={parts.milestones}
        weekly={parts.weekly}
        once={parts.once}
        metrics={plan.metrics}
        slots={slots}
        proposal={proposal}
        onEdit={setEditing}
        onAdd={setAdding}
      />

      <div className="mt-8 flex flex-col gap-3 pb-6">
        {problem && <p className="type-body-s">{problem}</p>}
        <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-end [&>*]:w-full sm:[&>*]:w-auto">
          <Button onClick={changeSomething}>Change something</Button>
          <Button variant="primary" disabled={!canStart} onClick={() => void start()}>
            Start this plan
          </Button>
        </div>
        {!canStart && !starting && (
          <p className="type-caption sm:text-right">Add something weekly or for this week to start.</p>
        )}
      </div>

      {editing && (
        <PlanLineSheet
          line={editing}
          metric={plan.metrics?.find((m) => m.id === metaOf(editing).metric_id)}
          months={months}
          slot={slots[editing.id]}
          canTime={Boolean(placed?.on)}
          task={plan.tasks?.find((t) => t.id === metaOf(editing).task_id)}
          onRemove={() => void remove(editing)}
          onClose={() => setEditing(null)}
        />
      )}
      {adding && <PlanLineSheet kind={adding} goalId={goalId} months={months} onClose={() => setAdding(null)} />}
      {goalSheet && (
        <Sheet open onClose={() => setGoalSheet(false)} title="Your goal">
          <GoalForm goalId={goalId} goal={goal} onSaved={() => setGoalSheet(false)} />
        </Sheet>
      )}
    </>
  );
}

/** The goal's outcome, weeks and hours a week, typed by hand. */
function GoalForm({ goalId, goal, onSaved }: { goalId: string; goal: Row; onSaved?: () => void }) {
  const meta = metaOf(goal);
  const known = meta.outcome ?? (goal.title !== NEW_GOAL_TITLE ? goal.title : "");
  const [outcome, setOutcome] = useState(String(known ?? ""));
  const [weeks, setWeeks] = useState(Number(meta.weeks ?? DEFAULT_WEEKS));
  const [hoursAWeek, setHours] = useState(meta.weekly_minutes != null ? Number(meta.weekly_minutes) / 60 : DEFAULT_HOURS);
  const [saving, setSaving] = useState(false);
  const ready = outcome.trim().length > 0 && !saving;

  const save = async () => {
    setSaving(true);
    const fields: GoalFields = { outcome, weeks, weekly_minutes: Math.round(hoursAWeek * 60) };
    try {
      await saveGoalFields(goalId, fields);
      onSaved?.();
    } finally {
      setSaving(false);
    }
  };

  return (
    <form
      className="flex flex-col gap-6"
      onSubmit={(e) => {
        e.preventDefault();
        if (ready) void save();
      }}
    >
      <TextField
        label="What would you like to be true?"
        value={outcome}
        maxLength={200}
        onChange={(e) => setOutcome(e.target.value)}
      />
      <div className="flex flex-col gap-2">
        <span className="type-meta">How long</span>
        <Stepper label="Weeks" value={weeks} onChange={setWeeks} min={1} max={104} unit="weeks" />
      </div>
      <div className="flex flex-col gap-2">
        <span className="type-meta">Hours a week for it</span>
        <Stepper label="Hours a week" value={hoursAWeek} onChange={setHours} step={0.5} min={0.5} max={60} unit="h" />
      </div>
      <div className="flex justify-end">
        <Button variant="primary" type="submit" disabled={!ready}>
          {onSaved ? "Save" : "Next"}
        </Button>
      </div>
    </form>
  );
}
