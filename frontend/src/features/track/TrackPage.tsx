/**
 * Track: the overview and the builder in one (P1-14; SCREENS.md §7). Areas → tracker
 * panels → metric rows, edited in place through sheets. First run describes what to track
 * for Spark's sketch (P2-22, D-088), or builds by hand, or adds the starter check-in (D-052);
 * "Describe new trackers" opens the sketch later too.
 * The overview itself isn't separately designed; it follows §7.2's layout, solid because
 * everything here is yours.
 */

import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Illustration } from "../../components/Illustrations";
import { CompanionMark, Icon } from "../../components/icons";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { StatusDot } from "../../components/StatusPill";
import { CaptureButton } from "../capture/CaptureButton";
import { useTrackerCaptions } from "../today/data";
import { showToast } from "../../lib/toast";
import type { Area, Cadence, Metric, Tracker } from "../../lib/types";
import {
  type AreaNode,
  type Structure,
  type TrackerNode,
  addStarterCheckIn,
  unarchiveArea,
  unarchiveMetric,
  unarchiveTracker,
  useStructure,
} from "./data";
import { cadenceLabel, metricSummary } from "./rules";
import { AreaSheet, MetricSheet, TrackerSheet } from "./sheets";
import { DescribeForm } from "./Sketch";
import { useSketchJob } from "./useSketchJob";

type Editing =
  | { kind: "area"; area: Area | null }
  | { kind: "tracker"; tracker: Tracker | null; areaId: string }
  | { kind: "metric"; metric: Metric | null; tracker: TrackerNode }
  | null;

function AddButton({ children, onClick }: { children: string; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className="type-body-s min-h-tap rounded-full px-1 text-ink-muted">
      {children}
    </button>
  );
}

/** Spark's sketch is ready (or still being written) while you're elsewhere on Track. */
function SketchWaiting() {
  const state = useSketchJob();
  if (!state.areas && !state.jobId) return null;
  return (
    <Link
      to="/track/sketch"
      className="mb-6 flex min-h-tap items-center gap-2 rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3"
    >
      {state.areas ? (
        <>
          <span className="shrink-0 text-accent">
            <CompanionMark size={20} />
          </span>
          <span className="type-companion min-w-0 flex-1 text-[1.0625rem]">A first sketch is ready.</span>
          <span className="type-body-s shrink-0 underline underline-offset-4">Open</span>
        </>
      ) : (
        <span className="type-caption flex items-center gap-2">
          <StatusDot kind="orbit" />
          Sketching your trackers… this can take a minute
        </span>
      )}
    </Link>
  );
}

function FirstRun({ onBuild }: { onBuild: () => void }) {
  const state = useSketchJob();
  return (
    <section className="flex flex-col items-start py-2">
      <Illustration name="sapling" className="h-auto w-full max-w-[300px] text-ink" />
      <h2 className="mt-6 font-display text-[1.625rem] leading-tight [font-variation-settings:'SOFT'_100,'WONK'_1]">
        Nothing growing here yet.
      </h2>
      <p className="type-body mt-2 mb-6 max-w-[40ch] text-ink-muted">
        Describe what you’d like to track and I’ll sketch a structure you can edit.
      </p>
      {state.areas ? <SketchWaiting /> : <DescribeForm onBuild={onBuild} />}
      <button
        type="button"
        className="type-body-s mt-6 min-h-tap text-ink-muted underline underline-offset-4"
        onClick={async () => {
          await addStarterCheckIn([]);
          showToast("Check-in added");
        }}
      >
        Or start with a simple daily check-in
      </button>
    </section>
  );
}
function TrackerPanel({ tracker, onEdit, caption }: { tracker: TrackerNode; onEdit: (e: Editing) => void; caption?: string }) {
  return (
    <Panel>
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => onEdit({ kind: "tracker", tracker, areaId: tracker.area_id })}
          className="type-title min-h-tap min-w-0 flex-1 text-left"
        >
          {tracker.name}
        </button>
        <button
          type="button"
          onClick={() => onEdit({ kind: "tracker", tracker, areaId: tracker.area_id })}
          aria-label={`How often: ${cadenceLabel(tracker.cadence as Cadence, tracker.cadence_days)}. Change`}
          className="type-body-s inline-flex min-h-tap shrink-0 items-center gap-1 rounded-full border border-line-strong px-4"
        >
          {cadenceLabel(tracker.cadence as Cadence, tracker.cadence_days)}
          <Icon name="chevron" size={14} className="rotate-90" />
        </button>
      </div>
      {caption && tracker.metrics[0] && (
        <Link
          to="/history/$metricId"
          params={{ metricId: tracker.metrics[0].id }}
          aria-label={`${tracker.name} history: ${caption}`}
          className="type-caption -mt-1 inline-flex min-h-tap items-center underline-offset-4 [@media(hover:hover)]:hover:underline"
        >
          {caption}
        </Link>
      )}
      <ul>
        {tracker.metrics.map((metric) => (
          <li key={metric.id} className="border-t border-line">
            <button
              type="button"
              onClick={() => onEdit({ kind: "metric", metric, tracker })}
              className="flex min-h-tap w-full items-center gap-3 text-left"
            >
              <span className="type-body min-w-0 flex-1 truncate">{metric.name}</span>
              <span className="type-caption shrink-0">{metricSummary(metric)}</span>
              <Icon name="chevron" size={18} className="shrink-0 text-ink-muted" />
            </button>
          </li>
        ))}
      </ul>
      <AddButton onClick={() => onEdit({ kind: "metric", metric: null, tracker })}>+ Add metric</AddButton>
    </Panel>
  );
}

function AreaGroup({ area, onEdit, captions }: { area: AreaNode; onEdit: (e: Editing) => void; captions?: Map<string, string> }) {
  return (
    <section aria-labelledby={`area-${area.id}`} className="mt-8 first:mt-0">
      <button
        type="button"
        id={`area-${area.id}`}
        onClick={() => onEdit({ kind: "area", area })}
        className="mb-3 flex min-h-tap w-full items-baseline gap-2 text-left"
      >
        <span className="font-display text-[1.3125rem] [font-variation-settings:'SOFT'_100,'WONK'_1]">{area.name}</span>
        {!area.gamified && <span className="type-caption">levels off</span>}
      </button>
      <div className="space-y-2">
        {area.trackers.map((tracker) => (
          <TrackerPanel key={tracker.id} tracker={tracker} onEdit={onEdit} caption={captions?.get(tracker.id)} />
        ))}
      </div>
      <AddButton onClick={() => onEdit({ kind: "tracker", tracker: null, areaId: area.id })}>+ Add tracker</AddButton>
    </section>
  );
}

function Archived({ archived }: { archived: Structure["archived"] }) {
  const [open, setOpen] = useState(false);
  const count = archived.areas.length + archived.trackers.length + archived.metrics.length;
  if (count === 0) return null;
  const rows: { id: string; name: string; kind: string; restore: () => Promise<unknown> }[] = [
    ...archived.areas.map((a) => ({ id: a.id, name: a.name, kind: "Area", restore: () => unarchiveArea(a.id) })),
    ...archived.trackers.map((t) => ({ id: t.id, name: t.name, kind: "Tracker", restore: () => unarchiveTracker(t.id) })),
    ...archived.metrics.map((m) => ({ id: m.id, name: m.name, kind: "Metric", restore: () => unarchiveMetric(m.id) })),
  ];
  return (
    <section className="mt-10">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="type-meta min-h-tap">
        Archived · {count}
      </button>
      {open && (
        <ul>
          {rows.map((row) => (
            <li key={row.id} className="flex min-h-[52px] items-center gap-3 border-b border-line last:border-b-0">
              <span className="min-w-0 flex-1">
                <span className="type-body block">{row.name}</span>
                <span className="type-caption block">{row.kind} · history kept</span>
              </span>
              <Button onClick={() => void row.restore()}>Restore</Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function TrackPage() {
  const structure = useStructure();
  const forceEmpty = useDevState() === "empty";
  const [editing, setEditing] = useState<Editing>(null);
  const captions = useTrackerCaptions();
  const close = () => setEditing(null);

  const areas = structure?.areas ?? [];
  const empty = forceEmpty || (structure !== undefined && areas.length === 0 && structure.archived.areas.length === 0);

  return (
    <>
      <ScreenHeader title="Track" actions={<CaptureButton className="lg:hidden" />} />
      {structure === undefined ? null : empty ? (
        <FirstRun onBuild={() => setEditing({ kind: "area", area: null })} />
      ) : (
        <>
          <SketchWaiting />
          {areas.map((area) => (
            <AreaGroup key={area.id} area={area} onEdit={setEditing} captions={captions} />
          ))}
          <div className="mt-8 flex flex-wrap items-center gap-x-4">
            <AddButton onClick={() => setEditing({ kind: "area", area: null })}>+ Add area</AddButton>
            <Link to="/track/sketch" className="type-body-s inline-flex min-h-tap items-center px-1 text-accent">
              Describe new trackers
            </Link>
          </div>
          <Archived archived={structure.archived} />
        </>
      )}

      {editing?.kind === "area" && <AreaSheet area={editing.area} siblings={areas} onClose={close} />}
      {editing?.kind === "tracker" && (
        <TrackerSheet
          tracker={editing.tracker}
          areaId={editing.areaId}
          areas={areas}
          siblings={areas.find((a) => a.id === (editing.tracker?.area_id ?? editing.areaId))?.trackers ?? []}
          onClose={close}
        />
      )}
      {editing?.kind === "metric" && (
        <MetricSheet metric={editing.metric} trackerId={editing.tracker.id} siblings={editing.tracker.metrics} onClose={close} />
      )}
    </>
  );
}
