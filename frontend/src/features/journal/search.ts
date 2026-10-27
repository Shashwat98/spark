/** The journal entry's search params: `?think=1` opens it in Think with me (P2-19, D-085). */

export interface EntrySearch {
  think?: 1;
}

export function validateEntrySearch(search: Record<string, unknown>): EntrySearch {
  return Number(search.think) === 1 ? { think: 1 } : {};
}
