/**
 * Spark's tracker sketch (P2-22, SCREENS §7.1–7.2, D-088).
 *
 * - `DescribeForm`: "What would you like to keep an eye on?", **Sketch it** (AI; disabled
 *   with the reason when the laptop or its AI is away) and **Build it myself**. While the
 *   laptop writes it: "Sketching your trackers… this can take a minute" with the orbiting
 *   accent dot. You can leave; the sketch waits on Track.
 * - `SketchPage` (`/track/sketch`): "A first sketch", one group per area with its Levels
 *   switch, dashed tracker panels (solid once you edit them), metric rows opening the
 *   metric editor, "+ Add metric / tracker / area", and a fixed footer: Start over and
 *   Keep these {n} trackers. Keeping goes to Today with "Trackers ready · Undo".
 *
 * The sketch is on this device until it's kept (`lib/sketch.ts`); the sheets edit it in
 * their draft mode, so nothing reaches your trackers before Keep.
 */

import { Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { createPortal } from "react-dom";

import { useConnection } from "../../app/devState";
import { useDockHeight, useDockSlot } from "../../app/dock";
import { Button } from "../../components/Button";
import { CompanionMark, Icon } from "../../components/icons";
import { Panel } from "../../components/Panel";
import { StatusDot } from "../../components/StatusPill";
import { Switch } from "../../components/Switch";
import { aiUnavailableReason } from "../../lib/connection";
import { Refused } from "../../lib/http";
import * as sk from "../../lib/sketch";
import { showToast } from "../../lib/toast";
import type { Area, Cadence, Metric, Tracker } from "../../lib/types";
import { cadenceLabel, metricSummary } from "./rules";
import { useSketchJob } from "./useSketchJob";
import { AreaSheet, MetricSheet, TrackerSheet } from "./sheets";

const FOOTER_PX = 60; // the footer's row in the phone's dock, above the tab bar

export function DescribeForm({ onBuild }: { onBuild?: () => void }) {
  const state = useSketchJob();
  const away = aiUnavailableReason(useConnection());
  const [text, setText] = useState(state.text);
  const sketching = state.jobId !== null;

  const sketch = async () => {
    sk.setSketch({ text: text.trim(), problem: null });
    try {
      const job = await sk.requestSketch(text.trim());
      sk.setSketch({ jobId: job.job_id });
    } catch (error) {
      sk.setSketch({ problem: error instanceof Refused ? error.message : "The laptop didn’t answer. Try again in a moment." });
    }
  };

  return (
    <div className="w-full max-w-[560px]">
      <label htmlFor="describe" className="type-meta mb-2 block">
        What would you like to keep an eye on?
      </label>
      <textarea
        id="describe"
        rows={3}
        value={text}
        maxLength={1000}
        onChange={(e) => setText(e.target.value)}
        placeholder="Sleep, and practising guitar three times a week."
        className="block w-full resize-none rounded-l border border-line-strong bg-surface px-4 py-3 font-display text-[1.125rem] leading-[1.45] text-ink [font-variation-settings:'SOFT'_100,'WONK'_0,'opsz'_24] placeholder:text-ink-muted"
      />
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Button variant="primary" disabled={Boolean(away) || sketching || text.trim().length < 3} onClick={() => void sketch()}>
          Sketch it
        </Button>
        {onBuild && (
          <Button variant="ghost" onClick={onBuild}>
            Build it myself
          </Button>
        )}
        {away && <span className="type-caption">{away}</span>}
      </div>
      {sketching && (
        <p role="status" className="type-caption mt-3 flex items-center gap-2">
          <StatusDot kind="orbit" />
          Sketching your trackers… this can take a minute
        </p>
      )}
      {state.problem && <p className="type-body-s mt-3">{state.problem}</p>}
    </div>
  );
}

// ---------------------------------------------------------------- the sketch

type Editing =
  | { kind: "area"; area: sk.SketchArea | null }
  | { kind: "tracker"; tracker: sk.SketchTracker | null; areaKey: string }
  | { kind: "metric"; metric: sk.SketchMetric | null; tracker: sk.SketchTracker }
  | null;

// The sheets take rows; a sketch item is shaped like one, nothing more.
const asArea = (a: sk.SketchArea) => ({ id: a.key, name: a.name, gamified: a.gamified }) as unknown as Area;
const asTracker = (t: sk.SketchTracker) =>
  ({ id: t.key, name: t.name, cadence: t.cadence, cadence_days: t.cadence_days }) as unknown as Tracker;
const asMetric = (m: sk.SketchMetric) =>
  ({ id: m.key, name: m.name, type: m.type, unit: m.unit, options: m.options, target: m.target, version: 1 }) as unknown as Metric;

function AddButton({ children, onClick }: { children: string; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className="type-body-s min-h-tap rounded-full px-1 text-ink-muted">
      {children}
    </button>
  );
}

function SketchTrackerPanel({ tracker, onEdit, areaKey }: { tracker: sk.SketchTracker; onEdit: (e: Editing) => void; areaKey: string }) {
  const label = cadenceLabel(tracker.cadence as Cadence, tracker.cadence_days);
  return (
    <Panel
      className={tracker.edited ? "" : "border border-dashed border-accent bg-accent-soft!"}
      aria-label={`${tracker.name}${tracker.edited ? "" : " (Spark’s sketch)"}`}
    >
      <div className="flex items-center gap-3">
        <button type="button" onClick={() => onEdit({ kind: "tracker", tracker, areaKey })} className="type-title min-h-tap min-w-0 flex-1 text-left">
          {tracker.name}
        </button>
        <button
          type="button"
          onClick={() => onEdit({ kind: "tracker", tracker, areaKey })}
          aria-label={`How often: ${label}. Change`}
          className="type-body-s inline-flex min-h-tap shrink-0 items-center gap-1 rounded-full border border-line-strong px-4"
        >
          {label}
          <Icon name="chevron" size={14} className="rotate-90" />
        </button>
      </div>
      <ul>
        {tracker.metrics.map((metric) => (
          <li key={metric.key} className="border-t border-line">
            <button
              type="button"
              onClick={() => onEdit({ kind: "metric", metric, tracker })}
              className="flex min-h-tap w-full items-center gap-3 text-left"
            >
              <span className="type-body min-w-0 flex-1 truncate">{metric.name}</span>
              <span className="type-caption shrink-0">{metricSummary(asMetric(metric))}</span>
              <Icon name="chevron" size={18} className="shrink-0 text-ink-muted" />
            </button>
          </li>
        ))}
      </ul>
      {tracker.metrics.length === 0 && <p className="type-caption">Add a metric to keep this tracker.</p>}
      <AddButton onClick={() => onEdit({ kind: "metric", metric: null, tracker })}>+ Add metric</AddButton>
    </Panel>
  );
}

export function SketchPage() {
  const state = useSketchJob();
  const navigate = useNavigate();
  const [editing, setEditing] = useState<Editing>(null);
  const areas = state.areas;
  const close = () => setEditing(null);
  const dock = useDockSlot();
  useDockHeight(areas ? FOOTER_PX : 0);
  const change = (next: sk.SketchArea[]) => sk.setSketch({ areas: next });

  const header = (
    <div className="pb-2 pt-[22px] lg:pt-10">
      <Link to="/track" className="type-meta -ml-1 inline-flex min-h-tap items-center gap-1 pr-2">
        <Icon name="chevron" size={18} className="rotate-180" />
        Track
      </Link>
      <h1 className="type-display mt-1">{areas ? "A first sketch" : "Describe new trackers"}</h1>
    </div>
  );

  if (!areas) {
    return (
      <>
        {header}
        <p className="type-body mb-6 max-w-[40ch] text-ink-muted">
          Describe what you’d like to track and I’ll sketch a structure you can edit.
        </p>
        <DescribeForm />
      </>
    );
  }

  const count = sk.trackerCount(areas);
  const empty = sk.emptyTrackers(areas);
  const keep = async () => {
    const kept = await sk.keepSketch(areas);
    const { text } = state;
    sk.startOver(false);
    void navigate({ to: "/" });
    // Undo takes the trackers back and puts the sketch back as it was, to change and keep again.
    showToast("Trackers ready", async () => {
      await sk.unkeepSketch(kept);
      sk.setSketch({ text, areas, jobId: null, problem: null });
    });
  };

  const footer = (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <Button variant="ghost" onClick={() => sk.startOver()}>
        Start over
      </Button>
      <span className="flex items-center gap-3">
        {empty.length > 0 && count > 0 && <span className="type-caption">Each tracker needs a metric</span>}
        <Button variant="primary" disabled={count === 0 || empty.length > 0} onClick={() => void keep()}>
          {sk.keepLabel(count)}
        </Button>
      </span>
    </div>
  );

  return (
    <div>
      {header}
      <p className="mb-6 flex items-start gap-2">
        <span className="mt-1 shrink-0 text-accent">
          <CompanionMark size={20} />
        </span>
        <span className="type-companion">From what you wrote. Change anything before keeping it.</span>
      </p>

      {areas.map((area) => (
        <section key={area.key} aria-labelledby={`sketch-${area.key}`} className="mt-8 first:mt-0">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-x-4">
            <button
              type="button"
              id={`sketch-${area.key}`}
              onClick={() => setEditing({ kind: "area", area })}
              className="flex min-h-tap items-baseline text-left font-display text-[1.3125rem] [font-variation-settings:'SOFT'_100,'WONK'_1]"
            >
              {area.name}
            </button>
            <div className="w-40">
              <Switch label="Levels" checked={area.gamified} onChange={(gamified) => change(sk.editArea(areas, area.key, { gamified }))} />
            </div>
          </div>
          <div className="space-y-2">
            {area.trackers.map((tracker) => (
              <SketchTrackerPanel key={tracker.key} tracker={tracker} areaKey={area.key} onEdit={setEditing} />
            ))}
          </div>
          <AddButton onClick={() => setEditing({ kind: "tracker", tracker: null, areaKey: area.key })}>+ Add tracker</AddButton>
        </section>
      ))}
      <div className="mt-8">
        <AddButton onClick={() => setEditing({ kind: "area", area: null })}>+ Add area</AddButton>
      </div>

      {dock && createPortal(<div className="px-gutter py-2 sm:px-10 lg:hidden">{footer}</div>, dock)}
      <div className="sticky bottom-0 z-10 mt-10 hidden border-t border-line bg-paper py-3 lg:block">{footer}</div>
      {editing?.kind === "area" && (
        <AreaSheet
          area={editing.area ? asArea(editing.area) : null}
          siblings={[]}
          onClose={close}
          draft={{
            save: ({ name, gamified }) =>
              change(editing.area ? sk.editArea(areas, editing.area.key, { name, gamified }) : sk.addArea(areas, name, gamified)),
            remove: editing.area ? () => change(sk.removeArea(areas, editing.area!.key)) : undefined,
          }}
        />
      )}
      {editing?.kind === "tracker" && (
        <TrackerSheet
          tracker={editing.tracker ? asTracker(editing.tracker) : null}
          areaId={editing.areaKey}
          areas={[]}
          siblings={[]}
          onClose={close}
          draft={{
            save: (fields) =>
              change(
                editing.tracker ? sk.editTracker(areas, editing.tracker.key, fields) : sk.addTracker(areas, editing.areaKey, fields),
              ),
            remove: editing.tracker ? () => change(sk.removeTracker(areas, editing.tracker!.key)) : undefined,
          }}
        />
      )}
      {editing?.kind === "metric" && (
        <MetricSheet
          metric={editing.metric ? asMetric(editing.metric) : null}
          trackerId={editing.tracker.key}
          siblings={[]}
          onClose={close}
          sketch={{
            save: ({ name, config }) =>
              change(
                sk.setMetric(areas, editing.tracker.key, editing.metric?.key ?? null, {
                  name,
                  type: config.type as sk.SketchMetric["type"],
                  unit: config.unit ?? null,
                  options: (config.options as Record<string, unknown> | null | undefined) ?? null,
                  target: (config.target as Record<string, unknown> | null | undefined) ?? null,
                }),
              ),
            remove: editing.metric ? () => change(sk.setMetric(areas, editing.tracker.key, editing.metric!.key, null)) : undefined,
          }}
        />
      )}
    </div>
  );
}
