/**
 * Weekly adjust (P3-09, SCREENS §10.4, D-093, D-096, D-107), opened from the goal page and, on
 * Sundays, from Today's companion note. This week, Monday to Sunday, then next week.
 *
 * 1. **The companion's note** (a panel with the mark): `adjust_note`, narrating the device-synced
 *    week's SQL numbers, leading with what got done. It needs the laptop; offline it waits.
 * 2. **Planned and done:** "{planned} h planned · about {done} h done", then each thing: done
 *    (an ink circle with a check, muted text), partly done ("2 of 3" on the right), not started
 *    (an outline circle). A one-off not started offers **Carry over**. No crosses, no strikethrough.
 * 3. **Next week:** the hours free for this goal (a stepper, defaulting to P3-03's numbers).
 *    - Fewer than the plan's hours → "Next week looks tighter: about {n} hours free." with a
 *      specific lighter version (`lighten_week`) and [Use the lighter week] [Keep the full plan].
 *    - A lighter plan and the hours back → "Back to the full plan" (no AI needed).
 *    - **Next week's actions:** carried one-offs, then Spark's proposals (dashed accent) with
 *      Keep / Change / Skip, and "Add something for next week".
 * 4. **Set up next week** writes the plan's next version on the device (offline), once, with a
 *    toast and Undo. Nothing changes without that tap.
 *
 * Composed: SCREENS gives the parts, not the layout (flagged in DESIGN_REVIEW).
 */

import { useNavigate, useParams } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useState } from "react";

import { useConnection, useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip } from "../../components/Chip";
import { CompanionMark, Icon } from "../../components/icons";
import { TextField } from "../../components/Input";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { Sheet } from "../../components/Sheet";
import { Stepper } from "../../components/Stepper";
import { aiUnavailableReason } from "../../lib/connection";
import { dayKey, startOfWeek } from "../../lib/dates";
import { getDB } from "../../lib/db";
import {
  type LighterTarget,
  answered,
  askAdjustNote,
  askLighten,
  isWaiting,
  rememberJob,
  rememberedJob,
  unanswered,
  useAdjustNoteJob,
  useLightenJob,
} from "../../lib/goalAdjust";
import { adjustGoal, loadPlan } from "../../lib/goals";
import { goalFit, weekStats } from "../../lib/goalStats";
import { Unreachable } from "../../lib/http";
import { applyOps } from "../../lib/repo";
import { showToast } from "../../lib/toast";
import {
  type NextOnceChoice,
  canCarry,
  freeDefault,
  fullPlan,
  itemState,
  needsLighter,
  nextTargets,
  progressOf,
} from "./adjust";
import { duration, metaOf } from "./guide";
import { goalState } from "./list";
import { about, hours } from "./plan";

type Proposal = NextOnceChoice & { key: string; state: "proposed" | "kept" | "skipped" };

export function AdjustPage() {
  const { goalId } = useParams({ from: "/goals/$goalId/adjust" });
  const navigate = useNavigate();
  const dev = useDevState();
  const away = aiUnavailableReason(useConnection());
  const today = dayKey();
  const weekStart = startOfWeek(today);
  const data = useLiveQuery(async () => {
    const goal = await getDB().nodes.get(goalId);
    if (!goal || goal.deleted_at || goal.type !== "goal" || goalState(goal) === "draft" || goalState(goal) === "unstarted") {
      return null;
    }
    const [plan, stats, fit] = await Promise.all([loadPlan(goalId), weekStats(goalId, weekStart), goalFit(goalId, weekStart)]);
    return { goal, plan, stats, fit };
  }, [goalId, weekStart]);

  // ---- choices, kept until "Set up next week"
  const [carry, setCarry] = useState<ReadonlySet<string>>(new Set());
  const [changed, setChanged] = useState<Record<string, Partial<Proposal>>>({}); // Spark's, by key
  const [own, setOwn] = useState<Proposal[]>([]);
  const [free, setFree] = useState<number | null>(null); // minutes; null = the default
  const [lighterChoice, setLighterChoice] = useState<"lighter" | "full" | null>(null);
  const [backToFull, setBackToFull] = useState<boolean | null>(null);
  const [editing, setEditing] = useState<Proposal | "new" | null>(null);
  const [saving, setSaving] = useState(false);

  // ---- the note (asked once per goal and week)
  const [noteJobId, setNoteJobId] = useState<string | null>(() => rememberedJob("note", goalId, weekStart));
  const [noteProblem, setNoteProblem] = useState<string | null>(null);
  const noteJob = useAdjustNoteJob(noteJobId);
  const canAsk = !away && dev !== "error" && !!data;
  useEffect(() => {
    if (!canAsk || noteJobId) return;
    askAdjustNote(goalId, weekStart).then(
      (job) => {
        rememberJob("note", goalId, weekStart, job.job_id);
        setNoteJobId(job.job_id);
      },
      (e: unknown) => setNoteProblem(e instanceof Unreachable ? null : "Spark couldn’t look back at the week just now."),
    );
  }, [canAsk, noteJobId, goalId, weekStart]);
  // Spark's one-offs for next week, with what the person did to each (keep, change, skip).
  const proposals: Proposal[] | null = answered(noteJob)
    ? (noteJob!.next_week ?? []).map((o, n) => ({
        key: `p${n}`,
        title: o.title,
        minutes: o.minutes,
        task_id: o.task_id ?? null,
        state: "proposed" as const,
        ...changed[`p${n}`],
      }))
    : null;

  // ---- the hours free next week, and the lighter week
  const goalMinutes = data ? Number(metaOf(data.goal).weekly_minutes ?? 0) : 0;
  const freeMinutes = free ?? (data ? freeDefault(goalMinutes, data.fit) : 0);
  const planned = data?.fit.planned_minutes ?? 0;
  const tighter = !!data && needsLighter(freeMinutes, planned);
  const [lightenIds, setLightenIds] = useState<Record<number, string>>({}); // by minutes free
  const lightenJobId = tighter ? (lightenIds[freeMinutes] ?? rememberedJob("lighten", goalId, freeMinutes)) : null;
  const lightenJob = useLightenJob(lightenJobId);
  useEffect(() => {
    if (!tighter || !canAsk || lightenJobId) return;
    const timer = setTimeout(() => {
      askLighten(goalId, freeMinutes).then(
        (job) => {
          rememberJob("lighten", goalId, freeMinutes, job.job_id);
          setLightenIds((ids) => ({ ...ids, [freeMinutes]: job.job_id }));
        },
        () => undefined,
      );
    }, 700); // while the stepper is still moving, wait
    return () => clearTimeout(timer);
  }, [tighter, canAsk, lightenJobId, goalId, freeMinutes]);

  if (data === undefined) return null;
  const back = { to: "/goals/$goalId" as const, params: { goalId }, label: "Goal" };
  if (data === null) {
    return (
      <>
        <ScreenHeader title="Weekly adjust" back={{ to: "/goals", label: "Goals" }} />
        <p className="type-body">This goal has no week to look at here.</p>
      </>
    );
  }

  const { goal, plan, stats } = data;
  const items = dev === "empty" ? [] : stats.items;
  const lighterTargets: LighterTarget[] | null =
    lighterChoice === "lighter" && answered(lightenJob) && lightenJob!.free_minutes === freeMinutes ? lightenJob!.targets : null;
  const full = fullPlan(plan);
  const offerFull = !!full && !tighter && freeMinutes >= full.minutes;
  const next = [...(proposals ?? []), ...own].filter((p) => p.state === "kept");
  const choices = {
    weekStart,
    carry,
    next,
    lighter: tighter ? lighterTargets : null,
    backToFull: offerFull && backToFull === true,
  };
  const targets = nextTargets(plan, choices);
  const week = stats.week_number === null ? "" : stats.week_number <= stats.weeks ? `Week ${stats.week_number} of ${stats.weeks}` : `Week ${stats.week_number}`;
  const noteWaiting = !!noteJobId && isWaiting(noteJob);
  const noteFailed = noteProblem ?? (unanswered(noteJob) || dev === "error" ? "Spark couldn’t look back at the week just now." : null);

  const toggleCarry = (id: string) => {
    const nextCarry = new Set(carry);
    if (nextCarry.has(id)) nextCarry.delete(id);
    else nextCarry.add(id);
    setCarry(nextCarry);
  };

  const setProposal = (key: string, change: Partial<Proposal>) => {
    if (key.startsWith("p")) setChanged((c) => ({ ...c, [key]: { ...c[key], ...change } }));
    else setOwn((ps) => ps.map((p) => (p.key === key ? { ...p, ...change } : p)));
  };

  const save = async () => {
    if (!targets) return;
    setSaving(true);
    try {
      const undo = await adjustGoal(goalId, targets);
      showToast("Next week is set", () => void applyOps(undo));
      await navigate({ to: "/goals/$goalId", params: { goalId } });
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <ScreenHeader title="Your week" meta={[String(goal.title), week].filter(Boolean).join(" · ")} back={back} />

      {/* 1. The companion's note */}
      <Panel className="mb-7 flex items-start gap-3">
        <span className="mt-0.5 shrink-0">
          <CompanionMark />
        </span>
        <div className="min-w-0 flex-1">
          {answered(noteJob) && dev !== "error" ? (
            <p className="type-companion">{noteJob!.note}</p>
          ) : noteWaiting || (dev === "ai-working" && !noteFailed) ? (
            <p className="type-companion" aria-label="Spark is looking back at the week">
              …
            </p>
          ) : noteFailed ? (
            <div className="flex flex-col items-start gap-2">
              <p className="type-body-s">{noteFailed}</p>
              <Button
                variant="ghost"
                className="-ml-3"
                onClick={() => {
                  setNoteProblem(null);
                  setNoteJobId(null);
                  setChanged({});
                  sessionStorage.removeItem(`spark.adjust.note.${goalId}.${weekStart}`);
                }}
              >
                Try again
              </Button>
            </div>
          ) : (
            <p className="type-body-s text-ink-muted">{away ? `${away}. Spark’s note waits for it; the rest works now.` : "…"}</p>
          )}
        </div>
      </Panel>

      {/* 2. Planned and done */}
      <section aria-label="Planned and done" className="mb-7 flex flex-col gap-2">
        <h2 className="type-meta">Planned and done</h2>
        <p className="type-caption">
          {hours(stats.planned_minutes)} h planned · about {hours(stats.done_minutes)} h done
        </p>
        {items.length === 0 ? (
          <p className="type-body-s mt-1 text-ink-muted">Nothing was planned for this week.</p>
        ) : (
          <ul className="flex flex-col rounded-l bg-surface px-4 py-1">
            {items.map((item) => {
              const state = itemState(item);
              const carried = carry.has(item.target_id);
              return (
                <li key={item.target_id} className="flex min-h-[52px] items-center gap-3 border-b border-line py-2 last:border-b-0">
                  {state === "done" ? (
                    <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink" aria-hidden="true">
                      <Icon name="check" size={16} />
                    </span>
                  ) : (
                    <span className="size-6 shrink-0 rounded-full border border-line-strong" aria-hidden="true" />
                  )}
                  <span className="min-w-0 flex-1">
                    <span className={`type-body block ${state === "done" ? "text-ink-muted" : "text-ink"}`}>{item.title}</span>
                    <span className="sr-only">{state === "done" ? "Done" : state === "partly" ? "Partly done" : "Not started"}</span>
                    {carried && <span className="type-caption block">On next week’s list</span>}
                  </span>
                  {progressOf(item) && <span className="type-meta shrink-0">{progressOf(item)}</span>}
                  {canCarry(item) && (
                    <Chip selected={carried} onClick={() => toggleCarry(item.target_id)}>
                      {carried ? "Carried over" : "Carry over"}
                    </Chip>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </section>

      {/* 3. Next week */}
      <section aria-label="Next week" className="flex flex-col gap-5">
        <h2 className="type-meta">Next week</h2>
        <div className="flex flex-col gap-2">
          <span className="type-body text-ink">Hours free next week for this goal</span>
          <Stepper
            label="Hours free next week"
            value={freeMinutes / 60}
            onChange={(h) => {
              setFree(Math.round(h * 60));
              setLighterChoice(null);
            }}
            step={0.5}
            min={0}
            max={60}
            unit="h"
          />
          <p className="type-caption">The weekly plan takes {hours(planned)} h.</p>
        </div>

        {tighter && (
          <Panel className="flex flex-col gap-3 border border-dashed border-accent bg-transparent">
            <p className="type-companion">Next week looks tighter: {about(freeMinutes)} free.</p>
            {lighterChoice === "full" ? (
              <p className="type-body-s">Keeping the full plan.</p>
            ) : answered(lightenJob) && lightenJob!.free_minutes === freeMinutes ? (
              <>
                <p className="type-body text-ink">{lightenJob!.summary}</p>
                <p className="type-caption">
                  {hours(lightenJob!.lighter_minutes ?? 0)} h a week instead of {hours(lightenJob!.planned_minutes ?? planned)} h.
                </p>
              </>
            ) : away ? (
              <p className="type-caption">{away}. A lighter version waits for it.</p>
            ) : unanswered(lightenJob) || dev === "error" ? (
              <p className="type-caption">Spark couldn’t find a lighter week just now.</p>
            ) : (
              <p className="type-companion" aria-label="Spark is finding a lighter week">
                …
              </p>
            )}
            <div className="flex flex-wrap gap-2">
              <Chip
                selected={lighterChoice === "lighter"}
                disabled={!(answered(lightenJob) && lightenJob!.free_minutes === freeMinutes)}
                onClick={() => setLighterChoice(lighterChoice === "lighter" ? null : "lighter")}
              >
                Use the lighter week
              </Chip>
              <Chip selected={lighterChoice === "full"} onClick={() => setLighterChoice(lighterChoice === "full" ? null : "full")}>
                Keep the full plan
              </Chip>
            </div>
          </Panel>
        )}

        {offerFull && (
          <Panel className="flex flex-col gap-3 border border-dashed border-accent bg-transparent">
            <p className="type-companion">There’s room for the full plan again: {hours(full!.minutes)} h a week.</p>
            <div className="flex flex-wrap gap-2">
              <Chip selected={backToFull === true} onClick={() => setBackToFull(backToFull === true ? null : true)}>
                Back to the full plan
              </Chip>
              <Chip selected={backToFull === false} onClick={() => setBackToFull(backToFull === false ? null : false)}>
                Keep it lighter
              </Chip>
            </div>
          </Panel>
        )}

        <div className="flex flex-col gap-2">
          <h3 className="type-body text-ink">Next week’s actions</h3>
          <ul className="flex flex-col">
            {items
              .filter((i) => carry.has(i.target_id))
              .map((i) => (
                <li key={i.target_id} className="flex min-h-[52px] items-center gap-3 border-b border-line py-2">
                  <span className="min-w-0 flex-1">
                    <span className="type-body block text-ink">{i.title}</span>
                    <span className="type-caption block">Carried over · {duration(i.planned_minutes)}</span>
                  </span>
                </li>
              ))}
            {[...(proposals ?? []), ...own]
              .filter((p) => p.state !== "skipped")
              .map((p) => (
                <li
                  key={p.key}
                  className={`my-1 flex flex-col gap-2 rounded-l px-4 py-3 ${p.state === "proposed" ? "border border-dashed border-accent" : "bg-surface"}`}
                >
                  <span>
                    <span className={`type-body block ${p.state === "proposed" ? "text-accent" : "text-ink"}`}>{p.title}</span>
                    <span className="type-caption block">
                      {duration(p.minutes)}
                      {p.task_id ? " · already on your list" : ""}
                    </span>
                  </span>
                  <span className="flex flex-wrap gap-2">
                    {p.state === "proposed" ? (
                      <Chip onClick={() => setProposal(p.key, { state: "kept" })}>Keep</Chip>
                    ) : (
                      <Chip selected onClick={() => setProposal(p.key, { state: "proposed" })}>
                        Kept
                      </Chip>
                    )}
                    <Chip onClick={() => setEditing(p)}>Change</Chip>
                    <Chip onClick={() => setProposal(p.key, { state: "skipped" })}>Skip</Chip>
                  </span>
                </li>
              ))}
            <li>
              <button
                type="button"
                onClick={() => setEditing("new")}
                className="type-body-s flex min-h-tap w-full items-center gap-2 py-2 text-left text-ink-muted"
              >
                <Icon name="plus" size={18} />
                Add something for next week
              </button>
            </li>
          </ul>
          {proposals === null && !away && noteWaiting && <p className="type-caption">Spark is thinking of a few for next week.</p>}
        </div>
      </section>

      <div className="mt-8 flex flex-col items-stretch gap-2 pb-6 sm:items-end">
        <Button variant="primary" disabled={!targets || saving} onClick={() => void save()}>
          Set up next week
        </Button>
        {!targets && <p className="type-caption sm:text-right">Nothing to change. The plan keeps going as it is.</p>}
      </div>

      {editing && (
        <OnceSheet
          once={editing === "new" ? null : editing}
          onClose={() => setEditing(null)}
          onSave={(title, minutes) => {
            if (editing === "new") {
              setOwn((ps) => [...ps, { key: `own${ps.length}`, title, minutes, task_id: null, state: "kept" }]);
            } else {
              setProposal(editing.key, { title, minutes, state: "kept" });
            }
            setEditing(null);
          }}
        />
      )}
    </>
  );
}

/** Change a proposed one-off, or add one, for next week: its title and length. */
function OnceSheet({
  once,
  onClose,
  onSave,
}: {
  once: Proposal | null;
  onClose: () => void;
  onSave: (title: string, minutes: number) => void;
}) {
  const [title, setTitle] = useState(once?.title ?? "");
  const [minutes, setMinutes] = useState(once?.minutes ?? 30);
  const ready = title.trim().length > 0 && minutes > 0;
  return (
    <Sheet
      open
      onClose={onClose}
      title={once ? "Change it" : "Something for next week"}
      footer={
        <div className="flex justify-end">
          <Button variant="primary" disabled={!ready} onClick={() => onSave(title.trim(), minutes)}>
            {once ? "Keep this" : "Add"}
          </Button>
        </div>
      }
    >
      <div className="flex flex-col gap-5">
        <TextField label="What" value={title} maxLength={80} onChange={(e) => setTitle(e.target.value)} />
        <div className="flex flex-col gap-2">
          <span className="type-meta">How long</span>
          <Stepper label="Minutes" value={minutes} onChange={setMinutes} step={5} min={5} max={600} unit="min" />
        </div>
      </div>
    </Sheet>
  );
}
