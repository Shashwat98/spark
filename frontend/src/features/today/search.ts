/**
 * Today's search params: `?day=yesterday` logs for yesterday (backdating, P1-15). In the
 * URL so the back button leaves it, and so each state can be screenshotted.
 */

export interface TodaySearch {
  day?: "yesterday";
}

export function validateTodaySearch(search: Record<string, unknown>): TodaySearch {
  return search.day === "yesterday" ? { day: "yesterday" } : {};
}
