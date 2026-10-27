/**
 * "Link it to these?" in the capture sheet (P2-21, SCREENS §3.5, D-087): up to 3 related
 * ideas, topics or papers for what's being captured.
 *
 * - Asked only while the laptop is reachable, after an 800 ms pause with at least 12
 *   characters (a shared link's title is asked at once). It's the laptop's search
 *   (`POST /api/search`, an interactive job), polled until it's done.
 * - The sheet never waits: Save works whatever this is doing, and nothing shows until
 *   there's something to show.
 */

import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import type { components } from "./api-types";
import { apiJson, jsonBody } from "./http";

export type SearchJob = components["schemas"]["SearchJobOut"];
type Hit = components["schemas"]["SearchHitOut"];

export const MIN_CHARS = 12;
export const PAUSE_MS = 800;
export const SHOWN = 3;
const POLL_MS = 400;
const MAX_POLLS = 60;
const TYPES = new Set(["idea", "topic", "source"]);

export interface Related {
  id: string;
  title: string;
  type: string;
}

/** What to search for: a thought's text, or a shared link's title; null when too short. */
export function relatedQuery(type: string, main: string, title: string | null): string | null {
  const text = (type === "thought" ? main : type === "link" ? (title ?? "") : "").trim();
  if (type === "link") return text || null; // a shared link is asked at once
  return text.length >= MIN_CHARS ? text : null;
}

/** The first SHOWN distinct ideas, topics and papers among the hits. */
export function pickRelated(hits: Hit[]): Related[] {
  const out: Related[] = [];
  const seen = new Set<string>();
  for (const hit of hits) {
    if (!TYPES.has(hit.node_type) || seen.has(hit.node_id)) continue;
    seen.add(hit.node_id);
    out.push({ id: hit.node_id, title: hit.title, type: hit.node_type });
    if (out.length === SHOWN) break;
  }
  return out;
}

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export async function findRelated(q: string, fetchImpl?: typeof fetch): Promise<Related[]> {
  let job = await apiJson<SearchJob>("/api/search", jsonBody({ q, limit: 12 }), fetchImpl);
  for (let i = 0; i < MAX_POLLS && (job.status === "queued" || job.status === "running"); i++) {
    await pause(POLL_MS);
    job = await apiJson<SearchJob>(`/api/search/${job.job_id}`, {}, fetchImpl);
  }
  return job.status === "done" ? pickRelated(job.results) : [];
}

/** The value once it has stopped changing for `ms`. */
function useSettled<T>(value: T, ms: number): T {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), ms);
    return () => clearTimeout(timer);
  }, [value, ms]);
  return settled;
}

/** Related items for the query, after the pause; the last answer stays while the next comes. */
export function useRelated(q: string | null, enabled: boolean, immediate = false): Related[] {
  const settled = useSettled(q, immediate ? 0 : PAUSE_MS);
  const query = useQuery({
    queryKey: ["related", settled],
    queryFn: () => findRelated(settled!),
    enabled: enabled && settled !== null,
    staleTime: 60_000,
    retry: false,
    placeholderData: (previous) => previous,
  });
  return enabled && q !== null ? (query.data ?? []) : [];
}
