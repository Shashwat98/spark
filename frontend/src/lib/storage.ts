/**
 * Ask the browser to keep this site's storage (ARCHITECTURE.md §4): without it, Android
 * may evict IndexedDB, and with it the outbox of unsynced captures, under storage
 * pressure. Chrome grants it to installed PWAs. Asked on launch until granted.
 */

export type PersistenceStatus = "persisted" | "best-effort" | "unsupported";

export async function requestPersistentStorage(): Promise<PersistenceStatus> {
  const storage = typeof navigator === "undefined" ? undefined : navigator.storage;
  if (!storage?.persist || !storage.persisted) return "unsupported";
  try {
    if (await storage.persisted()) return "persisted";
    return (await storage.persist()) ? "persisted" : "best-effort";
  } catch {
    return "best-effort";
  }
}

/** Whether storage is already persisted, without asking (for Settings). */
export async function persistenceStatus(): Promise<PersistenceStatus> {
  const storage = typeof navigator === "undefined" ? undefined : navigator.storage;
  if (!storage?.persisted) return "unsupported";
  try {
    return (await storage.persisted()) ? "persisted" : "best-effort";
  } catch {
    return "best-effort";
  }
}
