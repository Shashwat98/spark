/**
 * Client-generated ids for every synced row (CLAUDE.md non-negotiables): UUIDv7, so ids
 * sort by creation time.
 */

import { uuidv7 } from "uuidv7";

export function newId(): string {
  return uuidv7();
}
