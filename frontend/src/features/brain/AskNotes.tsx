/**
 * "Ask your notes" (P2-10, D-076): chat with notes. Since the Brain graph (P2-15) it lives
 * in the Brain's search, asking what was typed there. SCREENS has no screen for it, so it's
 * composed from existing components and flagged in DESIGN_REVIEW.
 *
 * The question becomes a job on the laptop; the answer grows as it's written (polled), in
 * the companion's voice, then lists the notes it cites. Laptop-only: offline it says it's
 * "available when your laptop is on", and with the laptop's AI off it says so.
 */

import { Link } from "@tanstack/react-router";
import { type FormEvent, useEffect, useRef, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { TextField } from "../../components/Input";
import { Panel } from "../../components/Panel";
import { StatusDot } from "../../components/StatusPill";
import { type ChatJob, answerStage, askNotes, isWaiting, useAnswer } from "../../lib/askNotes";
import type { ConnectionState } from "../../lib/connection";

const LAST_ASKED = "spark.askNotes.last";

interface Asked {
  jobId: string;
  question: string;
}

function remembered(): Asked | null {
  try {
    const raw = sessionStorage.getItem(LAST_ASKED);
    return raw ? (JSON.parse(raw) as Asked) : null;
  } catch {
    return null;
  }
}

function remember(asked: Asked): void {
  try {
    sessionStorage.setItem(LAST_ASKED, JSON.stringify(asked));
  } catch {
    // a private window: the answer just isn't kept across visits
  }
}

const STAGE_LINE = {
  waiting: "Waiting for the laptop’s AI…",
  reading: "Reading your notes…",
} as const;

function Answer({ job }: { job: ChatJob }) {
  return (
    <div className="mt-4 space-y-3">
      <p className="type-companion whitespace-pre-wrap" aria-busy={job.partial}>
        {job.answer}
      </p>
      {!job.partial && job.citations.length > 0 && (
        <div>
          <p className="type-meta mb-1.5">From your notes</p>
          <ol className="space-y-1.5">
            {job.citations.map((c) => (
              <li key={c.n}>
                {/* A cited note opens its page (P2-14). */}
                <Link
                  to="/note/$noteId"
                  params={{ noteId: c.node_id }}
                  className="flex min-h-tap gap-2 rounded-s py-1"
                >
                  <span className="type-caption w-6 shrink-0 tabular-nums">[{c.n}]</span>
                  <span className="min-w-0">
                    <span className="type-body-s block break-words underline decoration-dotted underline-offset-4">
                      {c.title}
                    </span>
                    {c.where && <span className="type-caption block">{c.where}</span>}
                  </span>
                </Link>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

export function AskNotes({
  initialQuestion,
  autoAsk,
  className,
}: {
  initialQuestion?: string;
  autoAsk?: boolean;
  className?: string;
}) {
  return (
    <AskNotesPanel connection={useConnection()} initialQuestion={initialQuestion} autoAsk={autoAsk} className={className} />
  );
}

/** The panel for a given connection state (the dev `?state=` switch applied by AskNotes). */
export function AskNotesPanel({
  connection,
  initialQuestion,
  autoAsk = false,
  className = "mb-6 max-w-[560px]",
}: {
  connection: ConnectionState;
  /** What was typed in the Brain's search, to ask as is. */
  initialQuestion?: string;
  /** Ask the initial question straight away (chosen from the search). */
  autoAsk?: boolean;
  className?: string;
}) {
  const [question, setQuestion] = useState(() => initialQuestion?.trim() || remembered()?.question || "");
  const [asked, setAsked] = useState<Asked | null>(remembered);
  const [sending, setSending] = useState(false);
  const [sendFailed, setSendFailed] = useState(false);
  const offline = connection.laptopReachable === false;
  const aiOff = !offline && connection.aiAvailable === false;
  const job = useAnswer(asked?.jobId ?? null, !offline && !connection.signedOut);
  const waiting = sending || (asked !== null && (job === undefined || isWaiting(job)));
  const stage = answerStage(job);

  const ask = async (text: string) => {
    const q = text.trim();
    if (!q || offline || aiOff) return;
    setSending(true);
    setSendFailed(false);
    try {
      const started = await askNotes(q);
      const next = { jobId: started.job_id, question: q };
      remember(next);
      setAsked(next);
    } catch {
      setSendFailed(true);
    } finally {
      setSending(false);
    }
  };

  const asked0 = useRef(false);
  useEffect(() => {
    if (!autoAsk || asked0.current || !initialQuestion?.trim()) return;
    asked0.current = true;
    void ask(initialQuestion);
    // only once, for the question it was opened with
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void ask(question);
  };

  const unavailable = offline
    ? "Available when your laptop is on."
    : aiOff
      ? "AI is off on the laptop."
      : connection.signedOut
        ? "Sign in on this device to ask."
        : null;

  return (
    <Panel className={className}>
      <h2 className="type-title">Ask your notes</h2>
      <p className="type-caption mt-0.5">Spark answers from what you’ve saved, and shows where.</p>
      <form className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-end" onSubmit={submit}>
        <TextField
          label="Your question"
          hideLabel
          className="min-w-0 flex-1"
          placeholder="What did I save on sails?"
          maxLength={1000}
          autoComplete="off"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <Button type="submit" variant="primary" className="self-end" disabled={!question.trim() || unavailable !== null || waiting}>
          Ask
        </Button>
      </form>
      {unavailable && (
        <p role="status" className="type-caption mt-2">
          {unavailable}
        </p>
      )}
      {sendFailed && !unavailable && (
        <p role="status" className="type-caption mt-2">
          The laptop didn’t take the question. Try again in a moment.
        </p>
      )}
      {asked && !unavailable && (stage === "waiting" || stage === "reading") && (
        <p role="status" className="type-caption mt-3 flex items-center gap-2">
          <StatusDot kind="orbit" />
          {STAGE_LINE[stage]}
        </p>
      )}
      {asked && stage === "problem" && (
        <div className="mt-3">
          <p role="status" className="type-body-s text-ink-muted">
            Spark couldn’t answer that just now.
          </p>
          <Button className="mt-2" onClick={() => void ask(asked.question)} disabled={unavailable !== null}>
            Try again
          </Button>
        </div>
      )}
      {asked && job && job.answer && (stage === "writing" || stage === "done") && <Answer job={job} />}
    </Panel>
  );
}
