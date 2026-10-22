/**
 * One metric's log for a day, as a control sees it (SCREENS §2.4): every change shows at
 * once and saves 400 ms later, with no Save button. A burst of changes (taps on a
 * stepper, or typing until the field loses focus) is one edit, with one "Logged" toast
 * whose Undo puts the log back as it was before the burst. A pending save is never lost:
 * it's written when the panel unmounts or the page is hidden.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import type { DayKey } from "../../lib/dates";
import { showToast } from "../../lib/toast";
import type { Event } from "../../lib/types";
import { type LogValue, restoreLog, saveLog } from "./data";

export const SAVE_DELAY_MS = 400;

const versionOf = (log: Event | null) => (log ? `${log.id}:${log.updated_at}` : "none");

export interface LogControl {
  /** What the control shows: the pending change, else the saved log. */
  value: LogValue | null;
  /** Change the value; saves after the debounce. `announce: false` waits for `commit` to toast. */
  change: (value: LogValue | null, options?: { announce?: boolean }) => void;
  /** Save now and announce the edit (e.g. when a text field loses focus). */
  commit: () => void;
}

export function useLog(metricId: string, day: DayKey, log: Event | null): LogControl {
  // The draft remembers which saved version it was made against: once a save lands (or
  // another device's edit arrives), the saved log is shown again.
  const [draft, setDraft] = useState<{ value: LogValue | null; base: string } | null>(null);
  const latest = useRef({ metricId, day, logId: log?.id ?? null, log });
  const pending = useRef<{ value: LogValue | null; announce: boolean } | null>(null);
  const before = useRef<{ log: Event | null } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => {
    latest.current = { metricId, day, logId: log?.id ?? latest.current.logId, log };
  }, [metricId, day, log]);

  const flush = useCallback(async (announce: boolean) => {
    clearTimeout(timer.current);
    const change = pending.current;
    pending.current = null;
    const { metricId: id, day: forDay, logId } = latest.current;
    let savedId = logId;
    if (change) {
      savedId = await saveLog(id, forDay, logId, change.value);
      latest.current.logId = savedId;
    }
    if ((announce || change?.announce) && before.current) {
      const origin = before.current.log;
      before.current = null;
      showToast("Logged", () => void restoreLog(origin, savedId));
    }
  }, []);

  const change = useCallback<LogControl["change"]>(
    (value, options) => {
      const announce = options?.announce ?? true;
      before.current ??= { log: latest.current.log && { ...latest.current.log } };
      pending.current = { value, announce };
      setDraft({ value, base: versionOf(latest.current.log) });
      clearTimeout(timer.current);
      timer.current = setTimeout(() => void flush(false), SAVE_DELAY_MS);
    },
    [flush],
  );

  const commit = useCallback(() => void flush(true), [flush]);

  useEffect(() => {
    const onHide = () => {
      if (document.visibilityState === "hidden") void flush(false);
    };
    document.addEventListener("visibilitychange", onHide);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      void flush(false);
    };
  }, [flush]);

  const value = draft && draft.base === versionOf(log) ? draft.value : log ? fromLog(log) : null;
  return { value, change, commit };
}

function fromLog(log: Event): LogValue | null {
  return log.deleted_at ? null : { value_num: log.value_num, value_text: log.value_text };
}
