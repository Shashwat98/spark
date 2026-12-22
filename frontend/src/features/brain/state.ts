/**
 * The Brain tab's state (P2-15, SCREENS §4.2, §4.7): which node is in the middle and which
 * view is showing live in the URL (so Back steps through re-centres); the filters and the
 * last selected node are remembered per device.
 */

import type { GraphFilters } from "../../lib/graph";

export interface BrainSearch {
  node?: string;
  view?: "everything";
}

export function validateBrainSearch(search: Record<string, unknown>): BrainSearch {
  const out: BrainSearch = {};
  if (typeof search.node === "string" && search.node) out.node = search.node;
  if (search.view === "everything") out.view = "everything";
  return out;
}

/** The six types of the filter (SCREENS §4.7); a note takes people too. */
export const FILTER_TYPES = [
  { key: "idea", label: "Ideas", types: ["idea"] },
  { key: "note", label: "Notes", types: ["note", "person"] },
  { key: "source", label: "Papers", types: ["source"] },
  { key: "topic", label: "Topics", types: ["topic"] },
  { key: "goal", label: "Goals", types: ["goal", "milestone"] },
  { key: "journal_entry", label: "Journal", types: ["journal_entry"] },
] as const;

export type FilterType = (typeof FILTER_TYPES)[number]["key"];

export const TIME_CHOICES = [
  { days: 7, label: "Last 7 days" },
  { days: 30, label: "Last 30 days" },
  { days: 90, label: "Last 90 days" },
  { days: null, label: "All time" },
] as const;

export interface Filters {
  types: FilterType[];
  areas: string[];
  days: 7 | 30 | 90 | null;
}

export const NO_FILTERS: Filters = { types: [], areas: [], days: null };

const FILTERS_KEY = "spark.brain.filters";
const LAST_KEY = "spark.brain.last";

export function loadFilters(): Filters {
  try {
    const raw = JSON.parse(localStorage.getItem(FILTERS_KEY) ?? "null") as Partial<Filters> | null;
    if (!raw) return NO_FILTERS;
    const known = new Set<string>(FILTER_TYPES.map((t) => t.key));
    return {
      types: (raw.types ?? []).filter((t): t is FilterType => known.has(t)),
      areas: (raw.areas ?? []).filter((a) => typeof a === "string"),
      days: raw.days === 7 || raw.days === 30 || raw.days === 90 ? raw.days : null,
    };
  } catch {
    return NO_FILTERS;
  }
}

export function saveFilters(filters: Filters): void {
  try {
    localStorage.setItem(FILTERS_KEY, JSON.stringify(filters));
  } catch {
    // storage blocked: the filters last for this visit
  }
}

export function lastSelected(): string | null {
  try {
    return localStorage.getItem(LAST_KEY);
  } catch {
    return null;
  }
}

export function rememberSelected(id: string): void {
  try {
    localStorage.setItem(LAST_KEY, id);
  } catch {
    // not remembered; the graph opens on the newest idea next time
  }
}

/** The filters as the local graph reads them. */
export function graphFilters(filters: Filters, now: Date = new Date()): GraphFilters {
  const types = filters.types.length
    ? new Set<string>(FILTER_TYPES.filter((t) => filters.types.includes(t.key)).flatMap((t) => [...t.types]))
    : null;
  return {
    types,
    areas: filters.areas.length ? new Set(filters.areas) : null,
    since: filters.days ? new Date(now.getTime() - filters.days * 86_400_000) : null,
  };
}

/** The chip labels: "All types", "Ideas", "Ideas + 2"; "All areas", "Learning"; "Last 90 days". */
export function chipLabels(filters: Filters, areaNames: Map<string, string>) {
  const many = (names: string[], all: string) =>
    names.length === 0 ? all : names.length === 1 ? names[0]! : `${names[0]} + ${names.length - 1}`;
  return {
    types: many(
      FILTER_TYPES.filter((t) => filters.types.includes(t.key)).map((t) => t.label),
      "All types",
    ),
    areas: many(
      filters.areas.map((id) => areaNames.get(id) ?? "").filter(Boolean),
      "All areas",
    ),
    time: TIME_CHOICES.find((c) => c.days === filters.days)?.label ?? "All time",
  };
}
