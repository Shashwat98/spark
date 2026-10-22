/**
 * Track: the overview and the builder in one (P1-14; SCREENS.md §7). Areas → tracker
 * panels → metric rows, edited in place through sheets. Phase 1 has no LLM, so Spark's
 * sketch is hidden and first run offers the starter check-in or building by hand (D-052).
 * The overview itself isn't separately designed; it follows §7.2's layout, solid because
 * everything here is yours.
 */

import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Illustration } from "../../components/Illustrations";
import { Icon } from "../../components/icons";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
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

function FirstRun({ onBuild }: { onBuild: () => void }) {
  return (
    <section className="flex flex-col items-start py-2">
      <Illustration name="sapling" className="h-auto w-full max-w-[300px] text-ink" />
      <h2 className="mt-6 font-display text-[1.625rem] leading-tight [font-variation-settings:'SOFT'_100,'WONK'_1]">
        Nothing growing here yet.
      </h2>
      <p className="type-body mt-2 max-w-[34ch] text-ink-muted">
        Start with a simple daily check-in, or build your own areas and trackers.
      </p>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Button
          variant="primary"
          onClick={async () => {
            await addStarterCheckIn([]);
            showToast("Check-in added");
          }}
        >
          Add the starter check-in
        </Button>
        <Button variant="ghost" onClick={onBuild}>
          Build it myself
        </Button>
      </div>
      <p className="type-caption mt-3">The check-in is energy and mood on a 1–5 scale, plus one line. Edit or remove it any time.</p>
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
          {areas.map((area) => (
            <AreaGroup key={area.id} area={area} onEdit={setEditing} captions={captions} />
          ))}
          <div className="mt-8">
            <AddButton onClick={() => setEditing({ kind: "area", area: null })}>+ Add area</AddButton>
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
