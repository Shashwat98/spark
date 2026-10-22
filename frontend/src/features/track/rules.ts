/**
 * Tracking rules on the device, mirroring backend/app/services/tracking_rules.py (D-025,
 * D-027, D-040) so the builder says what's wrong before anything syncs, with the same
 * words. If these two ever disagree, the server wins and the change "needs a look".
 */

import { formatValue } from "../../lib/format";
import type { Cadence, Metric, MetricType } from "../../lib/types";

export type CheckResult = { ok: true } | { ok: false; reason: string };
const ok: CheckResult = { ok: true };
const no = (reason: string): CheckResult => ({ ok: false, reason });

// ---------------------------------------------------------------- cadence (D-025)

export const WEEKDAYS = [
  { iso: 1, short: "M", name: "Monday", abbr: "Mon" },
  { iso: 2, short: "T", name: "Tuesday", abbr: "Tue" },
  { iso: 3, short: "W", name: "Wednesday", abbr: "Wed" },
  { iso: 4, short: "T", name: "Thursday", abbr: "Thu" },
  { iso: 5, short: "F", name: "Friday", abbr: "Fri" },
  { iso: 6, short: "S", name: "Saturday", abbr: "Sat" },
  { iso: 7, short: "S", name: "Sunday", abbr: "Sun" },
] as const;

export function checkCadence(cadence: Cadence, days: readonly number[] | null | undefined): CheckResult {
  const list = [...new Set(days ?? [])];
  if (cadence === "daily" || cadence === "whenever") {
    return list.length ? no(`A ${cadence} tracker doesn’t take days.`) : ok;
  }
  if (list.some((d) => d < 1 || d > 7)) return no("Days are ISO weekdays: 1 (Monday) to 7 (Sunday).");
  if (cadence === "weekly" && list.length !== 1) return no("A weekly tracker needs exactly one day.");
  if (cadence === "days" && list.length === 0) return no("Pick at least one day.");
  return ok;
}

/** "Daily", "Weekly · Sun", "Mon, Wed, Fri", "Whenever". */
export function cadenceLabel(cadence: Cadence, days: readonly number[] | null | undefined): string {
  const names = [...(days ?? [])].sort().map((d) => WEEKDAYS[d - 1]?.abbr ?? "?");
  if (cadence === "weekly") return `Weekly · ${names[0] ?? "pick a day"}`;
  if (cadence === "days") return names.length === 7 ? "Every day" : names.join(", ") || "Pick days";
  return cadence === "daily" ? "Daily" : "Whenever";
}

// ---------------------------------------------------------------- metrics (D-027, D-040)

export const METRIC_TYPES: readonly { type: MetricType; label: string }[] = [
  { type: "boolean", label: "Yes / no" },
  { type: "number", label: "Number" },
  { type: "scale", label: "1–5 scale" },
  { type: "duration", label: "Duration" },
  { type: "choice", label: "Choice" },
  { type: "text", label: "Free text" },
];

export const typeLabel = (type: MetricType) => METRIC_TYPES.find((t) => t.type === type)?.label ?? type;

export interface MetricConfig {
  type: MetricType;
  unit?: string | null;
  options?: Record<string, unknown> | null;
  target?: { value: number; per: "day" | "week"; direction?: "at_least" | "at_most" } | null;
}

export function checkMetric(config: MetricConfig): CheckResult {
  const { type, unit, options, target } = config;
  if (unit && type !== "number") return no(`A ${type} metric doesn’t take a unit.`);
  if (target && type !== "number" && type !== "duration") return no(`A ${type} metric doesn’t take a target.`);
  if (target && !(target.value > 0)) return no("Target: it needs to be more than 0.");
  if (type === "choice") {
    const choices = (options?.choices as string[] | undefined)?.map((c) => c.trim()).filter(Boolean) ?? [];
    if (choices.length < 2 || choices.length > 6) return no("A choice metric needs 2 to 6 choices.");
    if (new Set(choices.map((c) => c.toLowerCase())).size !== choices.length) {
      return no("Options for a choice metric: choices must be different from each other.");
    }
  }
  if (type === "number" && options?.step !== undefined && !(Number(options.step) > 0)) {
    return no("Options for a number metric: step should be greater than 0.");
  }
  if (type === "duration" && Array.isArray(options?.quick_minutes)) {
    const minutes = options.quick_minutes as number[];
    if (minutes.length === 0 || minutes.length > 6 || minutes.some((m) => !(m > 0) || !Number.isInteger(m))) {
      return no("Quick amounts are 1 to 6 whole minutes.");
    }
  }
  return ok;
}

/** The row summary from SCREENS §7.2: "Number · h · aim 7½", "1–5", "Choice · 3 options"… */
export function metricSummary(metric: Pick<Metric, "type" | "unit" | "options" | "target">): string {
  const target = metric.target as MetricConfig["target"];
  const aim = (value: number) => `aim ${formatValue(value)}${target?.per === "week" ? " a week" : ""}`;
  switch (metric.type) {
    case "boolean":
      return "Yes / no";
    case "scale":
      return "1–5";
    case "text":
      return "Text";
    case "choice": {
      const n = ((metric.options?.choices as unknown[]) ?? []).length;
      return `Choice · ${n} ${n === 1 ? "option" : "options"}`;
    }
    case "duration":
      return target ? `Duration · ${aim(target.value / 60)}` : "Duration";
    case "number":
      return ["Number", metric.unit, target ? aim(target.value) : null].filter(Boolean).join(" · ");
    default:
      return metric.type;
  }
}

// ---------------------------------------------------------------- the starter check-in

/** PRODUCT.md: "a suggested default tracker (energy, mood, one line). Editable and deletable." */
export const STARTER_CHECK_IN = {
  area: { name: "Health", gamified: true },
  tracker: { name: "Check-in", cadence: "daily" as Cadence, cadence_days: null },
  metrics: [
    { name: "Energy", type: "scale" as MetricType, options: { labels: { "1": "drained", "5": "full" } } },
    { name: "Mood", type: "scale" as MetricType, options: { labels: { "1": "low", "5": "bright" } } },
    { name: "One line", type: "text" as MetricType, options: null },
  ],
};
