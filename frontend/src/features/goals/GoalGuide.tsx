/**
 * The goal guide (P3-06, SCREENS §10.2, D-104): + New goal to the plan in four steps, full
 * screen (no tab bar).
 *
 * 1. **The conversation** (P3-04, D-102): one companion question at a time with quick replies,
 *    turns styled like Think with me. The draft goal holds it on the device, so leaving and
 *    coming back resumes it. When it's done the goal becomes whole and the week total, if
 *    asked, is saved to Settings.
 * 2. **Milestones** and 3. **Weekly** (P3-05, D-103): the laptop's proposal arrives by sync as
 *    suggested nodes and shows inline, with "Looks right" / "Change". Tapping a line edits it.
 *    "Change" (D-104) asks what to change; whatever is typed goes to Spark with the plan as
 *    it stands, and a new proposal replaces it.
 * 4. **Your plan**: the plan screen (P3-07).
 *
 * Waiting is the inline "…" line, never the loader. With the laptop away the conversation
 * waits ("Needs the laptop") and **Write a plan yourself** is offered; with its AI off, "AI is
 * off on the laptop".
 */

import { Link, useNavigate, useParams } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";

import { useConnection, useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { CompanionMark, Icon } from "../../components/icons";
import { StatusPill } from "../../components/StatusPill";
import { aiUnavailableReason } from "../../lib/connection";
import { getDB } from "../../lib/db";
import {
  type Clarify,
  type ClarifyJob,
  addQuestion,
  answer,
  askNext,
  conversation,
  finishDraft,
  isWaiting,
  nextStep,
  useClarifyTurn,
} from "../../lib/goalClarify";
import { arrived, askPlan, isPlanWaiting, usePlanJob } from "../../lib/goalPlan";
import { type Plan, type Row, loadPlan } from "../../lib/goals";
import { planMinutes } from "../../lib/goalStats";
import { Refused, Unreachable } from "../../lib/http";
import { saveGoalWeekMinutes } from "../../lib/settings";
import { getSyncEngine } from "../../lib/sync";
import { type Passed, STEPS, duration, hasProposal, isDraft, metaOf, proposalOf, readPassed, stepOf, writePassed } from "./guide";
import { PlanLineSheet } from "./PlanLineSheet";
import { PlanSections } from "./PlanSections";

const CHANGE_QUESTION = "What would you change?";
const ARRIVAL_SYNC_MS = 2_000;

function Question({ text, busy = false }: { text: string; busy?: boolean }) {
  return (
    <div className="flex gap-2">
      <span className="mt-1 shrink-0 text-accent">
        <CompanionMark size={20} />
      </span>
      <p className="type-companion" aria-busy={busy}>
        {text}
      </p>
    </div>
  );
}

const Answer = ({ text }: { text: string }) => (
  <p className="journal-answer pl-[30px] whitespace-pre-wrap text-ink">{text}</p>
);

/** "…" where the companion's next words will appear (SCREENS §9.3's slow AI). */
const Thinking = ({ label }: { label: string }) => (
  <p className="type-companion pl-[30px]" aria-label={label}>
    …
  </p>
);

function GuideHeader({ step, name }: { step: number; name: string }) {
  return (
    <header className="pt-[22px] pb-6 lg:pt-10">
      <Link to="/goals" className="type-meta -ml-1 mb-2 inline-flex min-h-tap items-center gap-1 pr-2">
        <Icon name="chevron" size={18} className="rotate-180" />
        Goals
      </Link>
      <p className="type-meta">
        Step {step} of {STEPS} · {name}
      </p>
      <div className="mt-2 flex gap-1" role="progressbar" aria-valuemin={1} aria-valuemax={STEPS} aria-valuenow={step} aria-label="Steps">
        {Array.from({ length: STEPS }, (_, i) => (
          <span key={i} className={`h-[3px] flex-1 rounded-full ${i < step ? "bg-ink" : "bg-line"}`} />
        ))}
      </div>
      <StatusPill className="mt-3" />
    </header>
  );
}

interface Note {
  asked: boolean;
  text: string;
  /** The step it was said at (2 milestones, 3 weekly): it's shown under that step. */
  step: number;
}

export function GoalGuidePage() {
  const { goalId } = useParams({ from: "/goals/$goalId/guide" });
  const navigate = useNavigate();
  const dev = useDevState();
  const connection = useConnection();
  const away = aiUnavailableReason(connection);
  const data = useLiveQuery(async () => {
    const goal = await getDB().nodes.get(goalId);
    if (!goal || goal.deleted_at || goal.type !== "goal") return null;
    const plan: Plan | undefined = isDraft(goal) ? undefined : await loadPlan(goalId);
    return { goal, plan };
  }, [goalId]);

  const [passed, setPassed] = useState<Passed>(() => readPassed(goalId));
  const [clarifyJobId, setClarifyJobId] = useState<string | null>(null);
  const [planJobId, setPlanJobId] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [notes, setNotes] = useState<Note[]>([]);
  const [changing, setChanging] = useState(false);
  const [editing, setEditing] = useState<Row | null>(null);
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const busy = useRef(false);
  const handled = useRef<string | null>(null);
  const clarifyJob = useClarifyTurn(clarifyJobId);
  const planJob = usePlanJob(planJobId);

  const goal = data?.goal;
  const plan = data?.plan;
  const step = goal ? stepOf(goal, passed) : 1;
  const clarify: Clarify = (goal && (metaOf(goal).clarify as Clarify | undefined)) || { turns: [], done: false };
  const next = goal && isDraft(goal) ? nextStep(clarify) : "done";
  const proposal = plan && hasProposal(plan) ? proposalOf(plan) : null;
  const planArrived = !!goal && !!planJob && planJob.status === "done" && arrived(goal, planJob.job_id);
  const planWaiting =
    planJobId !== null && !planArrived && (isPlanWaiting(planJob) || (planJob?.status === "done" && !planJob.skipped));
  const clarifyFailed = !!clarifyJob && !isWaiting(clarifyJob) && clarifyJob.status !== "done";
  const planFailed = !!planJob && !isPlanWaiting(planJob) && (planJob.status !== "done" || !!planJob.skipped);
  const shownProblem =
    problem ??
    (clarifyFailed ? "Spark couldn’t think of a question just now." : null) ??
    (planFailed ? "Spark couldn’t draft a plan just now." : null) ??
    (dev === "error" ? "Spark couldn’t answer just now." : null);

  const fail = useCallback((error: unknown, fallback: string) => {
    // Unreachable: the effects below ask again once the laptop's back.
    if (!(error instanceof Unreachable)) setProblem(error instanceof Refused ? error.message : fallback);
  }, []);

  // Step 1: ask for the next question whenever one is due and the AI can run.
  useEffect(() => {
    if (next !== "ask" || clarifyJobId || away || problem || busy.current) return;
    busy.current = true;
    // Read the conversation as stored: the live view can lag a write by a render, and asking
    // with the last question unanswered is refused.
    conversation(goalId)
      .then((stored) => (nextStep(stored) === "ask" ? askNext(goalId) : null))
      .then((job) => job && setClarifyJobId(job.job_id), (e: unknown) => fail(e, "Spark couldn’t ask just now."))
      .finally(() => {
        busy.current = false;
      });
  }, [next, clarifyJobId, away, problem, goalId, fail]);

  // A finished turn: keep its question, or finish the draft when the conversation is done.
  useEffect(() => {
    const job: ClarifyJob | undefined = clarifyJob;
    if (!job || isWaiting(job) || handled.current === job.job_id) return;
    handled.current = job.job_id;
    if (job.status !== "done") return; // shown as a problem, below
    const settle = job.done
      ? finishDraft(goalId, job).then((weekMinutes) => {
          if (weekMinutes !== null) void saveGoalWeekMinutes(weekMinutes).catch(() => undefined);
        })
      : job.turn?.asks
        ? addQuestion(goalId, { ...job.turn, asks: job.turn.asks }).then(() => undefined)
        : Promise.resolve();
    void settle.then(
      () => setClarifyJobId(null),
      () => setProblem("Spark couldn’t keep that question."),
    );
  }, [clarifyJob, goalId]);

  // Steps 2–3: a whole goal with no proposal yet asks for one.
  useEffect(() => {
    if (!goal || isDraft(goal) || proposal || planJobId || away || problem || busy.current) return;
    busy.current = true;
    askPlan(goalId)
      .then((job) => setPlanJobId(job.job_id), (e: unknown) => fail(e, "Spark couldn’t draft a plan just now."))
      .finally(() => {
        busy.current = false;
      });
  }, [goal, proposal, planJobId, away, problem, goalId, fail]);

  // A finished plan job: its nodes come with the next sync, so pull until they're here.
  useEffect(() => {
    if (!planJob || isPlanWaiting(planJob) || planArrived) return;
    if (planJob.status !== "done" || planJob.skipped) return; // shown as a problem, below
    void getSyncEngine().syncNow();
    const timer = setInterval(() => void getSyncEngine().syncNow(), ARRIVAL_SYNC_MS);
    return () => clearInterval(timer);
  }, [planJob, planArrived]);

  // Step 4 is the plan screen.
  useEffect(() => {
    if (step === 4) void navigate({ to: "/goals/$goalId", params: { goalId } });
  }, [step, goalId, navigate]);

  // Keep the newest line above the answer bar.
  const end = useRef<HTMLDivElement>(null);
  const latest = `${clarify.turns.length}:${next}:${step}:${notes.length}:${planWaiting}:${String(clarifyJob?.turn?.question ?? "")}`;
  useEffect(() => {
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    end.current?.scrollIntoView({ block: "end", behavior: still ? "auto" : "smooth" });
  }, [latest]);

  if (data === undefined) return null;
  if (data === null || !goal) {
    return (
      <>
        <GuideHeader step={1} name="Goal" />
        <p className="type-body">This goal isn’t on this phone.</p>
      </>
    );
  }

  const pass = (to: Passed) => {
    writePassed(goalId, to);
    setPassed(to);
    setChanging(false);
  };

  const sendChange = (text: string) => {
    setNotes((n) => [...n, { asked: changing, text, step }]);
    setChanging(false);
    setPlanJobId(null);
    askPlan(goalId, { note: text }).then(
      (job) => setPlanJobId(job.job_id),
      (e: unknown) => fail(e, "Spark couldn’t change the plan just now."),
    );
  };

  const waitingQuestion = next === "answer" ? clarify.turns[clarify.turns.length - 1]! : null;
  const send = (event?: FormEvent) => {
    event?.preventDefault();
    const text = draft.trim();
    if (step === 1) {
      if (!waitingQuestion) return;
      void answer(goalId, text);
    } else {
      if (!text || planWaiting || away) return;
      sendChange(text);
    }
    setDraft("");
    if (input.current) input.current.style.height = "auto";
  };

  const retry = () => {
    setProblem(null);
    setClarifyJobId(null);
    setPlanJobId(null);
    handled.current = null;
  };

  // What was said at a step ("What would you change?" and the answer), under that step.
  const notesAt = (at: number) => (
    <>
      {notes
        .filter((note) => note.step === at)
        .map((note, i) => (
          <li key={`note-${at}-${i}`} className="flex flex-col gap-2">
            {note.asked && <Question text={CHANGE_QUESTION} />}
            <Answer text={note.text} />
          </li>
        ))}
      {changing && step === at && (
        <li>
          <Question text={CHANGE_QUESTION} />
        </li>
      )}
    </>
  );

  const writeYourself = () => void navigate({ to: "/goals/$goalId", params: { goalId } });
  const partial = clarifyJob && isWaiting(clarifyJob) && clarifyJob.turn?.question ? clarifyJob.turn.question : "";
  const talkWaiting = step === 1 && next === "ask" && !shownProblem;
  const weekly = proposal ? planMinutes(proposal.weekly.map((t) => metaOf(t))) : 0;
  const given = Number(metaOf(goal).weekly_minutes ?? 0);
  const canSend = step === 1 ? Boolean(waitingQuestion) : Boolean(draft.trim()) && !planWaiting && !away && !!proposal;

  return (
    <>
      <GuideHeader step={Math.min(step, STEPS)} name={String(goal.title)} />
      <section aria-label="Goal guide" className="pb-44">
        <ol className="flex flex-col gap-5" aria-live="polite">
          {clarify.turns.map((turn, i) => (
            <li key={i} className="flex flex-col gap-2">
              <Question text={turn.question} />
              {turn.answer ? <Answer text={turn.answer} /> : null}
              {turn.answer === null && turn.replies.length > 0 && (
                <ChipGroup label="Quick replies" className="pl-[30px]">
                  {turn.replies.map((reply) => (
                    <Chip key={reply} onClick={() => void answer(goalId, reply)}>
                      {reply}
                    </Chip>
                  ))}
                </ChipGroup>
              )}
            </li>
          ))}

          {talkWaiting && (
            <li>
              {partial ? (
                <Question text={partial} busy />
              ) : away ? (
                <AwayLine reason={away} onWrite={writeYourself} />
              ) : (
                <Thinking label="Spark is thinking of a question" />
              )}
            </li>
          )}

          {step >= 2 && proposal && (
            <li className="flex flex-col gap-3">
              <Question text="Here’s how the months could go." />
              <div className="pl-[30px]">
                <PlanSections milestones={proposal.milestones} proposal onEdit={setEditing} />
              </div>
            </li>
          )}
          {step >= 2 && notesAt(2)}
          {step >= 3 && proposal && (
            <li className="flex flex-col gap-3">
              <Question
                text={
                  given
                    ? `And each week: about ${duration(weekly)} of the ${duration(given)} you have for it.`
                    : "And each week:"
                }
              />
              <div className="pl-[30px]">
                <PlanSections
                  weekly={proposal.weekly}
                  once={proposal.once}
                  metrics={plan?.metrics}
                  proposal
                  onEdit={setEditing}
                />
              </div>
            </li>
          )}
          {step >= 3 && notesAt(3)}


          {step >= 2 && (planWaiting || (!proposal && !shownProblem)) && (
            <li>
              {away ? (
                <p className="type-caption pl-[30px]">{away} · the plan waits</p>
              ) : (
                <Thinking label="Spark is drafting a plan" />
              )}
            </li>
          )}

          {step >= 2 && proposal && !planWaiting && !changing && (
            <li>
              <ChipGroup label="Quick replies" className="pl-[30px]">
                <Chip onClick={() => pass(step === 2 ? "milestones" : "weekly")}>Looks right</Chip>
                <Chip
                  disabled={Boolean(away)}
                  onClick={() => {
                    setChanging(true);
                    input.current?.focus();
                  }}
                >
                  Change
                </Chip>
              </ChipGroup>
              {away && <p className="type-caption mt-2 pl-[30px]">{away}</p>}
            </li>
          )}
        </ol>

        {shownProblem && (
          <div className="mt-5 flex flex-wrap items-center gap-3 pl-[30px]">
            <p className="type-body-s">{shownProblem}</p>
            <Button variant="ghost" onClick={retry}>
              Try again
            </Button>
          </div>
        )}
        <div ref={end} aria-hidden="true" className="scroll-mb-40" />
      </section>

      <form
        onSubmit={send}
        className="journal-bar fixed inset-x-0 bottom-0 z-10 border-t border-line bg-paper px-gutter pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 sm:px-10 lg:left-[88px] xl:px-14"
      >
        <div className="mx-auto flex max-w-[680px] items-end gap-3 lg:mx-0">
          <label className="min-w-0 flex-1">
            <span className="sr-only">Your answer</span>
            <textarea
              ref={input}
              value={draft}
              rows={1}
              placeholder="Or type your answer…"
              className="journal-answer block max-h-40 w-full resize-none bg-transparent py-2 text-ink outline-none placeholder:text-ink-muted"
              onChange={(e) => {
                setDraft(e.target.value);
                e.target.style.height = "auto";
                e.target.style.height = `${e.target.scrollHeight}px`;
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
            />
          </label>
          <Button disabled={!canSend} type="submit">
            {step === 1 && waitingQuestion && !draft.trim() ? "Skip" : "Send"}
          </Button>
        </div>
        <p className="type-caption mx-auto mt-1 max-w-[680px] lg:mx-0">You can change everything before the plan starts.</p>
      </form>

      {editing && (
        <PlanLineSheet
          line={editing}
          metric={plan?.metrics?.find((m) => m.id === metaOf(editing).metric_id)}
          onClose={() => setEditing(null)}
        />
      )}
    </>
  );
}

function AwayLine({ reason, onWrite }: { reason: string; onWrite: () => void }) {
  return (
    <div className="flex flex-col items-start gap-3 pl-[30px]">
      <p className="type-caption">{reason}</p>
      <Button onClick={onWrite}>Write a plan yourself</Button>
    </div>
  );
}
