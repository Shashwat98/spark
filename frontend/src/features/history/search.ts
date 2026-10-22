/** Metric history's search params: `?range=90` and `?view=table` (30 days and the chart are the defaults). */

export interface HistorySearch {
  range?: 90;
  view?: "table";
}

export function validateHistorySearch(search: Record<string, unknown>): HistorySearch {
  return {
    ...(Number(search.range) === 90 ? { range: 90 as const } : {}),
    ...(search.view === "table" ? { view: "table" as const } : {}),
  };
}
