/**
 * Polls the laptop for Spark's sketch while it's being written (P2-22, D-088), and keeps it
 * on the device once it's ready, so you can leave and find it on Track.
 */

import { useQuery } from "@tanstack/react-query";

import { getDB } from "../../lib/db";
import * as sk from "../../lib/sketch";

const POLL_MS = 2000;

export function useSketchJob(): sk.SketchState {
  const state = sk.useSketch();
  useQuery({
    queryKey: ["sketch", state.jobId],
    enabled: state.jobId !== null,
    retry: false,
    refetchInterval: (q) => (q.state.data === "done" ? false : POLL_MS),
    queryFn: async () => {
      const job = await sk.readSketch(state.jobId!);
      if (job.status === "done" && job.sketch) {
        const areas = await getDB().areas.toArray();
        sk.setSketch({ jobId: null, areas: sk.fromApi(job.sketch, areas), problem: null });
        return "done";
      }
      if (job.status === "failed" || job.status === "parked") {
        sk.setSketch({ jobId: null, problem: "Spark couldn’t sketch that just now. Try again, or build it yourself." });
        return "done";
      }
      return job.status;
    },
  });
  return state;
}

