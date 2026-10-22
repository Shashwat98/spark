/**
 * Metric history (SCREENS.md §8, P1-17): how one metric has gone over 30 or 90 days,
 * plainly, without judgement. Opened from a tracker's name or consistency caption on
 * Today or Track. Everything is computed on the device from local logs (lib/history.ts).
 */

import { Link, useNavigate, useParams, useRouter, useSearch } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";

import { Chip, ChipGroup } from "../../components/Chip";
import { EmptyState } from "../../components/EmptyState";
import { Icon } from "../../components/icons";
import { Panel } from "../../components/Panel";
import { StatusPill } from "../../components/StatusPill";
import { type DayKey, dayKey } from "../../lib/dates";
import { getDB } from "../../lib/db";
import { formatValue } from "../../lib/format";
import { type HistoryRows, type MetricHistory, buildHistory, choiceCounts, displayValue } from "../../lib/history";
import { update } from "../../lib/repo";
import { showToast } from "../../lib/toast";
import { metricSummary } from "../track/rules";
import { Calendar, type ChartDay, ChoiceBars, LineChart, TextList } from "./charts";
import { longDate } from "./scale";

async function loadRows(): Promise<HistoryRows> {
  const db = getDB();
  const [areas, trackers, metrics, tasks, events] = await Promise.all([
    db.areas.toArray(),
    db.trackers.toArray(),
    db.metrics.toArray(),
    db.tasks.toArray(),
    db.events.where("kind").anyOf("metric_log", "task_done").toArray(),
  ]);
  return { areas, trackers, metrics, tasks, events } as unknown as HistoryRows;
}

/** The plotted number for a day: minutes for a duration, the value otherwise. */
const plotted = (h: MetricHistory, num: number | null) =>
  num === null ? null : h.metric.type === "duration" ? Math.round(num / 60) : num;

function DayTooltip({ h, day }: { h: MetricHistory; day: DayKey }) {
  const d = h.days.find((x) => x.day === day);
  const value = d?.logged ? displayValue(h.metric, d) : null;
  const others = h.siblings
    .map((s) => [s.name, h.siblingValues.get(s.id)?.get(day)] as const)
    .filter((pair): pair is readonly [string, string] => !!pair[1]);
  return (
    <>
      <p className="type-caption">{longDate(day)}</p>
      <p className={value ? "font-display text-[1.25rem] leading-tight [font-variation-settings:'SOFT'_100]" : "type-body-s text-ink-muted"}>
        {value ?? "Not logged"}
      </p>
      {others.map(([name, v]) => (
        <p key={name} className="type-caption">
          {name.toLowerCase()} {v}
        </p>
      ))}
    </>
  );
}

function Chart({ h, range }: { h: MetricHistory; range: 30 | 90 }) {
  const label = `${h.summary} ${h.logged} of ${range} days logged.`;
  const tooltip = (day: DayKey) => <DayTooltip h={h} day={day} />;
  const days: ChartDay[] = h.days.map((d) => ({ day: d.day, value: plotted(h, d.num) }));
  const stroke = range === 30 ? 2 : 1.5;
  const target = h.metric.target as { value: number; per: "day" | "week" } | null;
  switch (h.metric.type) {
    case "number":
    case "duration": {
      // A weekly aim isn't a line on a daily chart.
      const aim = target && target.per === "day" ? (h.metric.type === "duration" ? Math.round(target.value / 60) : target.value) : null;
      return (
        <LineChart
          days={days}
          target={aim === null ? null : { value: aim, label: `aim ${formatValue(aim)}` }}
          strokeWidth={stroke}
          label={label}
          tooltip={tooltip}
        />
      );
    }
    case "scale":
      return range === 30 ? (
        <Calendar
          days={days}
          kind="moon"
          label={label}
          tooltip={tooltip}
          describe={(d) => `${longDate(d.day)}: ${d.value === null ? "not logged" : `${d.value} of 5`}`}
        />
      ) : (
        <LineChart days={days} fixed={{ min: 1, max: 5 }} strokeWidth={stroke} label={label} tooltip={tooltip} />
      );
    case "boolean":
      return (
        <Calendar
          days={days}
          kind="dot"
          label={label}
          tooltip={tooltip}
          describe={(d) => `${longDate(d.day)}: ${d.value === null ? "not logged" : d.value === 1 ? "yes" : "not today"}`}
        />
      );
    case "choice":
      return (
        <ChoiceBars
          label={label}
          counts={choiceCounts(
            h.days.filter((d) => d.logged),
            (h.metric.options?.choices as string[] | undefined) ?? [],
          )}
        />
      );
    default: {
      const entries = h.days.filter((d) => d.logged && d.text).map((d) => ({ day: d.day, text: d.text! })).reverse();
      return entries.length ? <TextList entries={entries} /> : <p className="type-body-s text-ink-muted">Nothing written yet.</p>;
    }
  }
}

function HistoryTable({ h }: { h: MetricHistory }) {
  const rows = h.days
    .filter((d) => d.logged || h.siblings.some((s) => h.siblingValues.get(s.id)?.has(d.day)))
    .reverse();
  if (rows.length === 0) return <p className="type-body-s text-ink-muted">Nothing logged in this range.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left">
        <caption className="sr-only">{h.metric.name}, by day</caption>
        <thead>
          <tr className="type-caption">
            <th scope="col" className="py-2 pr-3 font-normal">
              Date
            </th>
            <th scope="col" className="py-2 pr-3 font-normal">
              {h.metric.name}
            </th>
            {h.siblings.map((s) => (
              <th key={s.id} scope="col" className="py-2 pr-3 font-normal">
                {s.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="type-body-s tabular-nums">
          {rows.map((d) => (
            <tr key={d.day} className="border-t border-line">
              <th scope="row" className="py-2 pr-3 font-normal whitespace-nowrap">
                {longDate(d.day)}
              </th>
              <td className="py-2 pr-3">{d.logged ? displayValue(h.metric, d) : "—"}</td>
              {h.siblings.map((s) => (
                <td key={s.id} className="py-2 pr-3">
                  {h.siblingValues.get(s.id)?.get(d.day) ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function HistoryPage() {
  const { metricId } = useParams({ from: "/history/$metricId" });
  const { range = 30, view } = useSearch({ from: "/history/$metricId" });
  const navigate = useNavigate({ from: "/history/$metricId" });
  const router = useRouter();
  const today = dayKey();
  const h = useLiveQuery(async () => buildHistory(await loadRows(), metricId, range, today), [metricId, range, today]);

  const back = () => (window.history.length > 1 ? router.history.back() : void navigate({ to: "/" }));

  const header = (
    <button type="button" onClick={back} className="type-meta -ml-1 mb-2 inline-flex min-h-tap items-center gap-1 pr-2">
      <Icon name="chevron" size={18} className="rotate-180" />
      Back
    </button>
  );

  if (h === undefined) return <div className="pt-[22px]">{header}</div>;
  if (h === null) {
    return (
      <div className="pt-[22px]">
        {header}
        <EmptyState illustration="pebble-and-sapling" title="This metric isn’t here any more." body="It may have been removed on another device." />
      </div>
    );
  }

  const turnOffLevels = async () => {
    await update("areas", h.area.id, { gamified: false });
    showToast(`Levels off for ${h.area.name}`, () => void update("areas", h.area.id, { gamified: true }));
  };

  return (
    <article className="pb-6">
      <header className="pt-[22px] lg:pt-10">
        {header}
        <p className="type-meta">
          {h.area.name} · {h.tracker.name}
        </p>
        <h1 className="font-display text-[1.75rem] leading-tight [font-variation-settings:'SOFT'_100,'WONK'_1]">{h.metric.name}</h1>
        <StatusPill className="mt-3" />
      </header>

      <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-2">
        <ChipGroup label="Range">
          {([30, 90] as const).map((r) => (
            <Chip key={r} selected={range === r} onClick={() => void navigate({ search: { range: r === 30 ? undefined : r, view }, replace: true })}>
              {r} days
            </Chip>
          ))}
        </ChipGroup>
        <button
          type="button"
          onClick={() => void navigate({ search: { range: range === 90 ? 90 : undefined, view: view === "table" ? undefined : "table" }, replace: true })}
          className="type-meta min-h-tap underline underline-offset-4"
        >
          {view === "table" ? "View as chart" : "View as table"}
        </button>
      </div>

      <p className="type-body mt-5">{h.summary}</p>
      {h.caption && <p className="type-caption mt-1">{h.caption}</p>}

      <Panel className="mt-4">{view === "table" ? <HistoryTable h={h} /> : <Chart h={h} range={range} />}</Panel>

      {h.siblings.length > 0 && (
        <section className="mt-8" aria-label="Related">
          <ul>
            {h.siblings.map((s) => (
              <li key={s.id} className="border-b border-line last:border-b-0">
                <Link
                  to="/history/$metricId"
                  params={{ metricId: s.id }}
                  search={{ range: range === 30 ? undefined : range }}
                  replace
                  className="flex min-h-[52px] items-center gap-3 py-2"
                >
                  <span className="min-w-0 flex-1">
                    <span className="type-body block">{s.name}</span>
                    <span className="type-caption block">{metricSummary(s)}</span>
                  </span>
                  <Icon name="chevron" size={20} className="shrink-0 text-ink-muted" />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {h.level !== null && (
        <footer className="mt-8 flex flex-wrap items-center gap-x-3 gap-y-1">
          <p className="type-caption">{h.level > 0 ? `${h.area.name} · Level ${h.level}` : h.area.name}</p>
          <button type="button" onClick={() => void turnOffLevels()} className="type-caption min-h-tap underline underline-offset-4">
            Turn off levels for {h.area.name}
          </button>
        </footer>
      )}
    </article>
  );
}
