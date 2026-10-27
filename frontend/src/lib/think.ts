/**
 * Think with me (P2-19, SCREENS §9.3, D-085). Each question is a job on the laptop that the
 * app polls, like "Ask your notes" (D-076). The answers are yours: each one is written into
 * the entry as it's sent, on the device first, so it survives a reload or the laptop going
 * away. A session adds its own "Thinking" section (questions in italics, answers plain);
 * a skipped question isn't written.
 */

import { useQuery } from "@tanstack/react-query";

import type { components } from "./api-types";
import { apiJson, jsonBody } from "./http";

export type ThinkJob = components["schemas"]["ThinkJobOut"];

export interface Turn {
  question: string;
  /** "" when skipped. */
  answer: string;
}

export const QUESTION_POLL_MS = 1000;
/** After about this many questions the companion offers to stop (SCREENS §9.3). */
export const PAUSE_EVERY = 5;

export function askNext(entryId: string, entry: string, turns: Turn[]): Promise<ThinkJob> {
  return apiJson<ThinkJob>("/api/journal/think", jsonBody({ entry_id: entryId, entry, turns }));
}

export function readQuestion(jobId: string): Promise<ThinkJob> {
  return apiJson<ThinkJob>(`/api/journal/think/${jobId}`);
}

export const isWaiting = (job: ThinkJob | undefined) => !job || job.status === "queued" || job.status === "running";

/** The question being written, polled until it's finished. */
export function useQuestion(jobId: string | null): ThinkJob | undefined {
  const query = useQuery({
    queryKey: ["think", jobId],
    queryFn: () => readQuestion(jobId!),
    enabled: jobId !== null,
    refetchInterval: (q) => (isWaiting(q.state.data) ? QUESTION_POLL_MS : false),
    retry: false,
  });
  return query.data;
}

/** Offer to stop after every PAUSE_EVERY questions answered or skipped. */
export function offerPause(answered: number): boolean {
  return answered > 0 && answered % PAUSE_EVERY === 0;
}

const clock = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });

/** "## Thinking · 21:40": where a session's exchange starts in the entry. */
export function thinkingHeading(at: Date): string {
  return `## Thinking · ${clock.format(at)}`;
}

const italic = (text: string) => `*${text.replace(/([*_])/g, "\\$1")}*`;

/** The entry with one more answered question; the session's heading comes first. */
export function withTurn(body: string, question: string, answer: string, sessionStart: Date | null): string {
  const head = body.trimEnd();
  const heading = sessionStart ? `${thinkingHeading(sessionStart)}\n\n` : "";
  return `${head}${head ? "\n\n" : ""}${heading}${italic(question)}\n\n${answer.trim()}\n`;
}

/** The last line written, for the quote at the top (Markdown marks left out). */
export function lastLine(body: string): string {
  const lines = body
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);
  const last = lines.at(-1) ?? "";
  return last
    .replace(/^#+\s*/, "")
    .replace(/^([-*]|\d+\.)\s+/, "")
    .replace(/^\*(.*)\*$/, "$1");
}

/** Has this entry been thought through with Spark? (The list's "Thought it through with Spark".) */
export function hasThinking(body: unknown): boolean {
  return /^## Thinking · /m.test(String(body ?? ""));
}
