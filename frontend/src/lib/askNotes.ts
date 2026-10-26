/**
 * Chat with notes (P2-10, D-076): a question becomes a job on the laptop, and the app polls
 * it about once a second. While the answer is written its text grows (`partial`); then the
 * validated answer arrives with the passages it cites. Laptop-only, so it's read from the
 * API, never from the device store, and only asked while the laptop's AI can run.
 */

import { useQuery } from "@tanstack/react-query";

import type { components } from "./api-types";
import { apiJson, jsonBody } from "./http";

export type ChatJob = components["schemas"]["ChatJobOut"];
export type Source = components["schemas"]["SourceOut"];

export const ANSWER_POLL_MS = 1000;

export function askNotes(question: string): Promise<ChatJob> {
  return apiJson<ChatJob>("/api/chat/notes", jsonBody({ question }));
}

export function readAnswer(jobId: string): Promise<ChatJob> {
  return apiJson<ChatJob>(`/api/chat/notes/${jobId}`);
}

export const isWaiting = (job: ChatJob | undefined) => job?.status === "queued" || job?.status === "running";

/** The answer to a question asked, polled until it's finished; undefined before the first read. */
export function useAnswer(jobId: string | null, enabled: boolean): ChatJob | undefined {
  const query = useQuery({
    queryKey: ["chat-notes", jobId],
    queryFn: () => readAnswer(jobId!),
    enabled: enabled && jobId !== null,
    refetchInterval: (q) => (isWaiting(q.state.data) || !q.state.data ? ANSWER_POLL_MS : false),
    retry: false,
  });
  return query.data;
}

export type AnswerStage = "waiting" | "reading" | "writing" | "done" | "problem";

/** Where the answer is, for the line above it. */
export function answerStage(job: ChatJob | undefined): AnswerStage {
  if (!job || job.status === "queued") return "waiting";
  if (job.status === "running") return job.answer ? "writing" : "reading";
  if (job.status === "done") return "done";
  return "problem";
}
