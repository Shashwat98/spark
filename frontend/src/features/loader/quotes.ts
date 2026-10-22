/**
 * Loading-screen quotes (D-035): one per launch, never any of the last three shown.
 * The set and its sources live in src/content/quotes.json.
 */

import data from "../../content/quotes.json";

export interface Quote {
  id: string;
  text: string;
  author: string;
  work: string;
  locator: string;
  translator: string;
  edition: string;
  source: string;
  verified: boolean;
}

export const QUOTES: readonly Quote[] = data.quotes;
export const AVOID_LAST = 3;
const RECENT_KEY = "spark.quotes.recent";

/** A random quote that isn't among the most recent `AVOID_LAST` ids. */
export function pickQuote(
  quotes: readonly Quote[],
  recent: readonly string[],
  random: () => number = Math.random,
): Quote {
  const avoid = new Set(recent.slice(-AVOID_LAST));
  const pool = quotes.filter((quote) => !avoid.has(quote.id));
  const from = pool.length > 0 ? pool : quotes;
  return from[Math.floor(random() * from.length)] ?? from[0]!;
}

export function recentQuoteIds(): string[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(RECENT_KEY) ?? "[]");
    return Array.isArray(parsed) ? parsed.filter((id): id is string => typeof id === "string") : [];
  } catch {
    return [];
  }
}

export function rememberQuote(id: string): void {
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify([...recentQuoteIds(), id].slice(-AVOID_LAST)));
  } catch {
    // Storage can be blocked; the next pick is then simply random.
  }
}

/** Pick the quote for this launch and remember it. */
export function quoteForThisLaunch(): Quote {
  const quote = pickQuote(QUOTES, recentQuoteIds());
  rememberQuote(quote.id);
  return quote;
}
