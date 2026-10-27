/**
 * The builder's editing sheets (SCREENS.md §7.2–7.4): area, tracker and metric. Each saves
 * to the device at once (it syncs later); archive comes with Undo, never a confirm.
 */

import { type ReactNode, useState } from "react";

import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { DayPicker } from "../../components/DayPicker";
import { TextField } from "../../components/Input";
import { Sheet } from "../../components/Sheet";
import { Switch } from "../../components/Switch";
import { showToast } from "../../lib/toast";
import type { Area, Cadence, Metric, MetricType, Tracker } from "../../lib/types";
import {
  addArea,
  addMetric,
  addTracker,
  archiveArea,
  archiveMetric,
  archiveTracker,
  move,
  newMetricVersion,
  normaliseDays,
  unarchiveArea,
  unarchiveMetric,
  unarchiveTracker,
  updateArea,
  updateMetric,
  updateTracker,
} from "./data";
import { type MetricDraft, configFrom, draftFrom } from "./metricDraft";
import { METRIC_TYPES, type MetricConfig, checkCadence, checkMetric, typeLabel } from "./rules";

/** Editing Spark's sketch instead of saving (P2-22): the sheet hands its fields back. */
export interface Draft<T> {
  save: (fields: T) => void;
  remove?: () => void;
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <fieldset className="mt-5 first:mt-0">
      <legend className="type-meta mb-2">{label}</legend>
      {children}
    </fieldset>
  );
}

function Reason({ text }: { text: string | null }) {
  return text ? <p className="type-caption mt-2">{text}</p> : null;
}

/** Move up / Move down, for reordering without drag (keyboard and phone friendly). */
function Reorder({ onMove, first, last }: { onMove: (direction: -1 | 1) => void; first: boolean; last: boolean }) {
  return (
    <Field label="Order">
      <div className="flex gap-2">
        <Button disabled={first} onClick={() => onMove(-1)}>
          Move up
        </Button>
        <Button disabled={last} onClick={() => onMove(1)}>
          Move down
        </Button>
      </div>
    </Field>
  );
}

// ---------------------------------------------------------------- area

export function AreaSheet({
  area,
  siblings,
  onClose,
  draft,
}: {
  area: Area | null; // null = new
  siblings: Area[];
  onClose: () => void;
  /** Editing Spark's sketch (P2-22): nothing is saved until it's kept. */
  draft?: Draft<{ name: string; gamified: boolean }>;
}) {
  const [name, setName] = useState(area?.name ?? "");
  const [gamified, setGamified] = useState(area?.gamified ?? true);
  const index = area ? siblings.findIndex((s) => s.id === area.id) : -1;

  const save = async () => {
    if (draft) draft.save({ name: name.trim(), gamified });
    else if (area) await updateArea(area.id, { name: name.trim(), gamified });
    else await updateArea((await addArea(name, siblings)).id, { gamified });
    onClose();
  };

  return (
    <Sheet
      open
      onClose={onClose}
      title={area ? "Area" : "New area"}
      footer={
        <>
          {area && draft?.remove && (
            <Button
              variant="ghost"
              onClick={() => {
                draft.remove!();
                onClose();
              }}
            >
              Remove
            </Button>
          )}
          {area && !draft && (
            <Button
              variant="ghost"
              onClick={async () => {
                await archiveArea(area.id);
                onClose();
                showToast(`${area.name} archived`, () => void unarchiveArea(area.id));
              }}
            >
              Archive
            </Button>
          )}
          <span className="flex-1" />
          <Button variant="primary" disabled={!name.trim()} onClick={() => void save()}>
            Save
          </Button>
        </>
      }
    >
      <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Health, Music, Career…" data-autofocus />
      <div className="mt-3">
        <Switch label="Levels" description="XP and a level for this area, shown as one quiet line." checked={gamified} onChange={setGamified} />
      </div>
      {area && !draft && (
        <Reorder
          first={index <= 0}
          last={index === siblings.length - 1}
          onMove={(direction) => void move("areas", siblings, area.id, direction)}
        />
      )}
    </Sheet>
  );
}

// ---------------------------------------------------------------- tracker

const CADENCES: { value: Cadence; label: string }[] = [
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "days", label: "Chosen days" },
  { value: "whenever", label: "Whenever" },
];

export function TrackerSheet({
  tracker,
  areaId,
  areas,
  siblings,
  onClose,
  draft,
}: {
  tracker: Tracker | null; // null = new
  areaId: string;
  areas: Area[];
  siblings: Tracker[];
  onClose: () => void;
  /** Editing Spark's sketch (P2-22): nothing is saved until it's kept. */
  draft?: Draft<{ name: string; cadence: Cadence; cadence_days: number[] | null }>;
}) {
  const [name, setName] = useState(tracker?.name ?? "");
  const [area, setArea] = useState(tracker?.area_id ?? areaId);
  const [cadence, setCadence] = useState<Cadence>((tracker?.cadence as Cadence) ?? "daily");
  const [days, setDays] = useState<number[]>(tracker?.cadence_days ?? []);
  const check = checkCadence(cadence, normaliseDays(cadence, days));
  const index = tracker ? siblings.findIndex((s) => s.id === tracker.id) : -1;

  const save = async () => {
    const fields = { name, cadence, cadence_days: normaliseDays(cadence, days) };
    if (draft) draft.save({ ...fields, name: name.trim() });
    else if (tracker) await updateTracker(tracker.id, { ...fields, name: name.trim(), area_id: area });
    else await addTracker(area, fields, siblings);
    onClose();
  };

  return (
    <Sheet
      open
      onClose={onClose}
      title={tracker ? "Tracker" : "New tracker"}
      footer={
        <>
          {tracker && draft?.remove && (
            <Button
              variant="ghost"
              onClick={() => {
                draft.remove!();
                onClose();
              }}
            >
              Remove
            </Button>
          )}
          {tracker && !draft && (
            <Button
              variant="ghost"
              onClick={async () => {
                await archiveTracker(tracker.id);
                onClose();
                // Deleting a tracker keeps its history archived (SCREENS §7.4).
                showToast(`${tracker.name} archived`, () => void unarchiveTracker(tracker.id));
              }}
            >
              Archive
            </Button>
          )}
          <span className="flex-1" />
          <Button variant="primary" disabled={!name.trim() || !check.ok} onClick={() => void save()}>
            Save
          </Button>
        </>
      }
    >
      <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Sleep, Guitar practice…" data-autofocus />
      {areas.length > 1 && !draft && (
        <Field label="Area">
          <ChipGroup label="Area">
            {areas.map((a) => (
              <Chip key={a.id} selected={a.id === area} onClick={() => setArea(a.id)}>
                {a.name}
              </Chip>
            ))}
          </ChipGroup>
        </Field>
      )}
      <Field label="How often">
        <ChipGroup label="How often" equal>
          {CADENCES.map((c) => (
            <Chip
              key={c.value}
              selected={cadence === c.value}
              onClick={() => {
                setCadence(c.value);
                if (c.value === "weekly") setDays((d) => d.slice(0, 1));
              }}
            >
              {c.label}
            </Chip>
          ))}
        </ChipGroup>
        {(cadence === "weekly" || cadence === "days") && (
          <div className="mt-3">
            <DayPicker
              label={cadence === "weekly" ? "Which day" : "Which days"}
              value={days}
              onChange={setDays}
              single={cadence === "weekly"}
            />
          </div>
        )}
        <Reason text={cadence === "whenever" ? "Not on Today’s panels; log it from “Log more” or here." : check.ok ? null : check.reason} />
      </Field>
      {tracker && !draft && (
        <Reorder
          first={index <= 0}
          last={index === siblings.length - 1}
          onMove={(direction) => void move("trackers", siblings, tracker.id, direction)}
        />
      )}
    </Sheet>
  );
}

// ---------------------------------------------------------------- metric

export function MetricSheet({
  metric,
  trackerId,
  siblings,
  onClose,
  sketch,
}: {
  metric: Metric | null; // null = new
  trackerId: string;
  siblings: Metric[];
  onClose: () => void;
  /** Editing Spark's sketch (P2-22): any type, no versions; saved only when it's kept. */
  sketch?: Draft<{ name: string; config: MetricConfig }>;
}) {
  const [name, setName] = useState(metric?.name ?? "");
  const [draft, setDraft] = useState<MetricDraft>(() => draftFrom(metric));
  const [changingType, setChangingType] = useState(Boolean(sketch));
  const set = (patch: Partial<MetricDraft>) => setDraft((d) => ({ ...d, ...patch }));
  const config = configFrom(draft);
  const check = checkMetric(config);
  const typeChanged = metric !== null && !sketch && draft.type !== metric.type;
  const index = metric ? siblings.findIndex((s) => s.id === metric.id) : -1;

  const save = async () => {
    if (sketch) sketch.save({ name: name.trim(), config });
    else if (!metric) await addMetric(trackerId, name, config, siblings);
    else if (typeChanged) await newMetricVersion(metric, name, config);
    else await updateMetric(metric.id, { name: name.trim(), unit: config.unit, options: config.options, target: config.target });
    onClose();
  };

  const typePicker = (
    <ChipGroup label="Type">
      {METRIC_TYPES.map((t) => (
        <Chip key={t.type} selected={draft.type === t.type} onClick={() => set({ type: t.type })}>
          {t.label}
        </Chip>
      ))}
    </ChipGroup>
  );

  return (
    <Sheet
      open
      onClose={onClose}
      title={metric ? "Metric" : "New metric"}
      footer={
        <>
          {metric && sketch?.remove && (
            <Button
              variant="ghost"
              onClick={() => {
                sketch.remove!();
                onClose();
              }}
            >
              Remove
            </Button>
          )}
          {metric && !sketch && (
            <Button
              variant="ghost"
              onClick={async () => {
                await archiveMetric(metric.id);
                onClose();
                showToast(`${metric.name} removed`, () => void unarchiveMetric(metric.id));
              }}
            >
              Remove
            </Button>
          )}
          <span className="flex-1" />
          <Button variant="primary" disabled={!name.trim() || !check.ok} onClick={() => void save()}>
            Save
          </Button>
        </>
      }
    >
      <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Hours, Quality, Pages…" data-autofocus />

      <Field label="Type">
        {!metric || changingType ? (
          <>
            {typePicker}
            {metric && !sketch && (
              <p className="type-caption mt-2">
                Changing the type starts a new version, so what you’ve already logged keeps its meaning.
              </p>
            )}
          </>
        ) : (
          <div className="flex items-center gap-3">
            <span className="type-body">{typeLabel(metric.type as MetricType)}</span>
            <Button variant="ghost" onClick={() => setChangingType(true)}>
              Change type
            </Button>
          </div>
        )}
      </Field>

      {draft.type === "number" && (
        <div className="mt-5 grid grid-cols-2 gap-3">
          <TextField label="Unit" value={draft.unit} onChange={(e) => set({ unit: e.target.value })} placeholder="h, km, pages" />
          <TextField label="Step" inputMode="decimal" value={draft.step} onChange={(e) => set({ step: e.target.value })} placeholder="1" />
        </div>
      )}
      {draft.type === "duration" && (
        <TextField
          className="mt-5"
          label="Quick amounts (minutes)"
          inputMode="numeric"
          value={draft.quickMinutes}
          onChange={(e) => set({ quickMinutes: e.target.value })}
          placeholder="15, 30, 45"
        />
      )}
      {draft.type === "scale" && (
        <div className="mt-5 grid grid-cols-2 gap-3">
          <TextField label="Word for 1" value={draft.label1} onChange={(e) => set({ label1: e.target.value })} placeholder="drained" />
          <TextField label="Word for 5" value={draft.label5} onChange={(e) => set({ label5: e.target.value })} placeholder="great" />
        </div>
      )}
      {draft.type === "choice" && (
        <Field label="Choices (2 to 6)">
          <div className="space-y-2">
            {draft.choices.map((choice, i) => (
              <div key={i} className="flex items-center gap-2">
                <TextField
                  label={`Choice ${i + 1}`}
                  hideLabel
                  className="flex-1"
                  value={choice}
                  onChange={(e) => set({ choices: draft.choices.map((c, j) => (j === i ? e.target.value : c)) })}
                />
                <Button
                  variant="ghost"
                  aria-label={`Remove choice ${i + 1}`}
                  disabled={draft.choices.length <= 2}
                  onClick={() => set({ choices: draft.choices.filter((_, j) => j !== i) })}
                >
                  ✕
                </Button>
              </div>
            ))}
          </div>
          {draft.choices.length < 6 && (
            <Button variant="ghost" className="mt-2" onClick={() => set({ choices: [...draft.choices, ""] })}>
              + Add choice
            </Button>
          )}
        </Field>
      )}
      {(draft.type === "number" || draft.type === "duration") && (
        <Field label="Target (optional; shown as a dashed line, never pass or fail)">
          <div className="flex items-center gap-3">
            <TextField
              label={draft.type === "duration" ? "Target in minutes" : "Target value"}
              hideLabel
              inputMode="decimal"
              className="w-28"
              value={draft.targetValue}
              onChange={(e) => set({ targetValue: e.target.value })}
              placeholder={draft.type === "duration" ? "min" : "aim"}
            />
            <ChipGroup label="Per">
              {(["day", "week"] as const).map((per) => (
                <Chip key={per} selected={draft.targetPer === per} onClick={() => set({ targetPer: per })}>
                  a {per}
                </Chip>
              ))}
            </ChipGroup>
          </div>
        </Field>
      )}

      <Reason text={check.ok ? (typeChanged ? "Saving starts version " + ((metric?.version ?? 1) + 1) + "." : null) : check.reason} />

      {metric && !sketch && (
        <Reorder
          first={index <= 0}
          last={index === siblings.length - 1}
          onMove={(direction) => void move("metrics", siblings, metric.id, direction)}
        />
      )}
    </Sheet>
  );
}
