/**
 * The dev-only `?state=empty|offline|ai-working|error` switch (DESIGN_WORKFLOW stage 4),
 * read from the router's search params on every screen. Ignored in production builds.
 */

import { useSearch } from "@tanstack/react-router";

import {
  type ConnectionState,
  type DevState,
  parseDevState,
  useConnectionStore,
  withDevState,
} from "../lib/connection";

export interface RootSearch {
  state?: DevState;
}

export function validateRootSearch(search: Record<string, unknown>): RootSearch {
  const state = import.meta.env.DEV ? parseDevState(search.state) : undefined;
  return state ? { state } : {};
}

export function useDevState(): DevState | undefined {
  return useSearch({ strict: false }).state;
}

/** Connection state with the dev switch applied. Use this in components. */
export function useConnection(): ConnectionState {
  return withDevState(useConnectionStore(), useDevState());
}
