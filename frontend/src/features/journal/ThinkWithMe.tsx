/**
 * Think with me (P2-19, SCREENS §9.3, D-085): the companion asks one short question at a
 * time about the entry, and your answers go into it as a "Thinking" section.
 *
 * - The last line you wrote is quoted at the top. Questions are in the companion's voice
 *   with its mark; answers in plain Fraunces 19, indented 30 px. No bubbles.
 * - While a question is being written there's an accent "…" line; typing is never blocked.
 *   Sending an empty answer skips the question (and nothing is written for it).
 * - After about 5 questions: "That's a good place to pause. Want to distill this?" with
 *   Distill (P2-20), Keep going and Done.
 * - With the laptop or its AI away, the next question waits ("Needs the laptop"); answers
 *   are still written into the entry, on the device.
 */

import { useQuery } from "@tanstack/react-query";
import { type FormEvent, useCallback, useEffect, useId, useRef, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { CompanionMark } from "../../components/icons";
import { aiUnavailableReason } from "../../lib/connection";
import { getDB } from "../../lib/db";
import { Refused, Unreachable } from "../../lib/http";
import { type Turn, askNext, isWaiting, lastLine, offerPause, useQuestion } from "../../lib/think";
import { saveTurn } from "./actions";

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

interface ThinkWithMeProps {
  entryId: string;
  onDone: () => void;
  /** "Want to distill this?" at the pause (P2-20). */
  onDistill: () => void;
}

export function ThinkWithMe({ entryId, onDone, onDistill }: ThinkWithMeProps) {
  const connection = useConnection();
  const away = aiUnavailableReason(connection);
  // What the entry said as the session began (after the editor's last save): read once.
  const session = useId();
  const entry = useQuery({
    queryKey: ["think-entry", entryId, session],
    queryFn: async () => String((await getDB().nodes.get(entryId))?.body ?? ""),
    staleTime: Infinity,
  });
  const snapshot = entry.data;
  const [turns, setTurns] = useState<Turn[]>([]); // answered (or skipped) this session
  const [jobId, setJobId] = useState<string | null>(null); // the question being written
  const [paused, setPaused] = useState(false);
  const [askProblem, setAskProblem] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const asking = useRef(false);
  const sessionStart = useRef<Date | null>(null);
  const job = useQuestion(jobId);

  const question = job?.status === "done" && job.question ? job.question : null;
  const jobProblem = job && !isWaiting(job) && !question ? "Spark couldn’t think of a question just now." : null;
  const problem = askProblem ?? jobProblem;

  const ask = useCallback(
    (asked: Turn[]) => {
      if (snapshot === undefined || asking.current) return;
      asking.current = true;
      askNext(entryId, snapshot, asked)
        .then(
          (started) => setJobId(started.job_id),
          (error: unknown) => {
            // Unreachable: asked again once the laptop's back (the effect below).
            if (!(error instanceof Unreachable)) {
              setAskProblem(error instanceof Refused ? error.message : "Spark couldn’t ask just now.");
            }
          },
        )
        .finally(() => {
          asking.current = false;
        });
    },
    [entryId, snapshot],
  );

  // A question is due when none is being written or waiting for an answer; it's asked as
  // soon as the laptop's AI can run (again).
  const due = jobId === null && !paused && !askProblem;
  useEffect(() => {
    if (due && !away) ask(turns);
  }, [due, away, ask, turns]);

  const send = (event?: FormEvent) => {
    event?.preventDefault();
    if (!question) return;
    const answer = draft.trim();
    const next = [...turns, { question, answer }];
    setTurns(next);
    setDraft("");
    setJobId(null); // the next question is due
    if (answer) {
      const first = sessionStart.current === null;
      if (first) sessionStart.current = new Date();
      void saveTurn(entryId, question, answer, first ? sessionStart.current : null);
    }
    if (offerPause(next.length)) setPaused(true);
  };

  const retry = () => {
    setAskProblem(null);
    setJobId(null);
  };

  const quote = snapshot ? lastLine(snapshot) : "";
  const waiting = !question && !paused && !problem;
  const partial = waiting && job?.question ? job.question : "";

  // Keep the newest question (or the offer to pause) above the answer bar.
  const end = useRef<HTMLDivElement>(null);
  const latest = `:${question ?? ""}:${Boolean(partial)}:${paused}:${problem ?? ""}`;
  useEffect(() => {
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    end.current?.scrollIntoView({ block: "end", behavior: still ? "auto" : "smooth" });
  }, [latest]);

  return (
    <section aria-label="Think with me" className="pb-40">
      {quote && (
        <blockquote className="journal-quote mb-6 border-b border-line pb-4 text-ink-muted">{quote}</blockquote>
      )}
      <ol className="flex flex-col gap-5" aria-live="polite">
        {turns.map((turn, i) => (
          <li key={i} className="flex flex-col gap-2">
            <Question text={turn.question} />
            {turn.answer ? <p className="journal-answer pl-[30px] whitespace-pre-wrap text-ink">{turn.answer}</p> : null}
          </li>
        ))}
        {question && (
          <li>
            <Question text={question} />
          </li>
        )}
        {waiting && (
          <li>
            {partial ? (
              <Question text={partial} busy />
            ) : away ? (
              <p className="type-caption pl-[30px]">{away} · the next question waits</p>
            ) : (
              <p className="type-companion pl-[30px]" aria-label="Spark is thinking of a question">
                …
              </p>
            )}
          </li>
        )}
      </ol>

      {problem && (
        <div className="mt-5 flex flex-wrap items-center gap-3 pl-[30px]">
          <p className="type-body-s">{problem}</p>
          <Button variant="ghost" onClick={retry}>
            Try again
          </Button>
        </div>
      )}

      {paused && (
        <div className="mt-6">
          <Question text="That’s a good place to pause. Want to distill this?" />
          <div className="mt-3 flex flex-wrap gap-3 pl-[30px]">
            <Button className="border-accent! text-accent!" onClick={onDistill}>
              Distill
            </Button>
            <Button onClick={() => setPaused(false)}>
              Keep going
            </Button>
            <Button variant="ghost" onClick={onDone}>
              Done
            </Button>
          </div>
        </div>
      )}
      <div ref={end} aria-hidden="true" className="scroll-mb-36" />

      <form
        onSubmit={send}
        className="journal-bar fixed inset-x-0 bottom-0 z-10 border-t border-line bg-paper px-gutter pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 sm:px-10 lg:left-[88px] xl:px-14"
      >
        <div className="mx-auto flex max-w-[680px] items-end gap-3 lg:mx-0">
          <label className="min-w-0 flex-1">
            <span className="sr-only">Your answer</span>
            <textarea
              value={draft}
              rows={1}
              autoFocus
              placeholder="Answer, or skip this one…"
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
          <Button disabled={!question} type="submit">
            {draft.trim() || !question ? "Send" : "Skip"}
          </Button>
        </div>
        <p className="type-caption mx-auto mt-1 max-w-[680px] lg:mx-0">Questions and answers stay in this entry.</p>
      </form>
    </section>
  );
}
