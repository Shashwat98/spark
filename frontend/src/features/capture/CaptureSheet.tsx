/**
 * Quick capture (SCREENS.md §3): get anything into Spark in one motion, from anywhere,
 * even offline. One sheet for the whole app (mounted in the shell). Phase 1 types:
 * thought, link, quick log and task; PDF waits for Phase 2's file storage (D-022). A link's
 * preview comes from the laptop while it's reachable (P2-07, D-073).
 * Companion suggestions, "Suggest a time" and "Also save the PDF" need the laptop's AI
 * or file storage, so they're absent until Phase 2 rather than shown as false promises.
 */

import { useEffect, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { DayPicker } from "../../components/DayPicker";
import { TextArea, TextField } from "../../components/Input";
import { Panel } from "../../components/Panel";
import { Sheet } from "../../components/Sheet";
import { describeConnection } from "../../lib/connection";
import { getDB } from "../../lib/db";
import { previewLines, useLinkPreview } from "../../lib/linkPreview";
import { showToast } from "../../lib/toast";
import { useStructure } from "../track/data";
import { CAPTURE_TYPES, type CaptureType, normaliseUrl } from "./rules";
import { canSave, saveCapture } from "./save";
import {
  type CaptureDraft,
  type OpenCapture,
  closeCapture,
  hasContent,
  initialDraft,
  rememberType,
  saveDraft,
  useCaptureRequest,
} from "./store";

const label = "type-meta mb-1.5 block";

/** Title, source and year: the laptop's when it's reachable, else the shared title and domain. */
function LinkPreviewCard({ url, sharedTitle }: { url: string; sharedTitle: string | null }) {
  const connection = useConnection();
  const preview = useLinkPreview(url, connection.laptopReachable === true && !connection.signedOut);
  const lines = previewLines(sharedTitle, url, preview);
  return (
    <Panel>
      <p className="type-title break-words">{lines.title}</p>
      <p className="type-caption mt-0.5">{lines.caption}</p>
      {lines.authors && <p className="type-caption mt-0.5">{lines.authors}</p>}
    </Panel>
  );
}

function AreaChips({ value, onChange }: { value: string | null; onChange: (id: string | null) => void }) {
  const areas = useStructure()?.areas ?? [];
  if (areas.length === 0) return null;
  return (
    <div>
      <p className={label}>Area</p>
      <ChipGroup label="Area">
        {areas.map((area) => (
          <Chip key={area.id} selected={value === area.id} onClick={() => onChange(value === area.id ? null : area.id)}>
            {area.name}
          </Chip>
        ))}
      </ChipGroup>
    </div>
  );
}

function TrackerChips({ value, onChange }: { value: string | null; onChange: (id: string | null) => void }) {
  const trackers = (useStructure()?.areas ?? []).flatMap((a) => a.trackers);
  if (trackers.length === 0) return null;
  return (
    <div>
      <p className={label}>Tracker (optional)</p>
      <ChipGroup label="Tracker">
        {trackers.map((t) => (
          <Chip key={t.id} selected={value === t.id} onClick={() => onChange(value === t.id ? null : t.id)}>
            {t.name}
          </Chip>
        ))}
      </ChipGroup>
    </div>
  );
}

function Fields({ draft, set }: { draft: CaptureDraft; set: (patch: Partial<CaptureDraft>) => void }) {
  switch (draft.type) {
    case "thought":
      return (
        <>
          <label htmlFor="capture-main" className="sr-only">
            Thought
          </label>
          <textarea
            id="capture-main"
            data-autofocus
            value={draft.main}
            onChange={(e) => set({ main: e.target.value })}
            placeholder="What’s on your mind?"
            rows={4}
            className={
              "-mx-2 block w-[calc(100%+1rem)] resize-none rounded-m bg-transparent px-2 py-1 font-display text-[1.3125rem] leading-[1.6] text-ink " +
              "[font-variation-settings:'SOFT'_100,'WONK'_0,'opsz'_24] placeholder:text-ink-muted"
            }
          />
          <ChipGroup label="Idea or note">
            <Chip selected={draft.thoughtKind === "idea"} onClick={() => set({ thoughtKind: "idea" })}>
              Idea
            </Chip>
            <Chip selected={draft.thoughtKind === "note"} onClick={() => set({ thoughtKind: "note" })}>
              Note
            </Chip>
          </ChipGroup>
          <AreaChips value={draft.areaId} onChange={(areaId) => set({ areaId })} />
        </>
      );
    case "link": {
      const url = normaliseUrl(draft.main);
      return (
        <>
          <TextField
            id="capture-main"
            data-autofocus
            label="Link"
            type="url"
            inputMode="url"
            autoComplete="off"
            placeholder="https://"
            value={draft.main}
            onChange={(e) => set({ main: e.target.value })}
          />
          {url && <LinkPreviewCard url={url} sharedTitle={draft.title} />}
          <TextArea label="Note (optional)" value={draft.note} onChange={(e) => set({ note: e.target.value })} rows={3} />
          <AreaChips value={draft.areaId} onChange={(areaId) => set({ areaId })} />
        </>
      );
    }
    case "quick_log":
      return (
        <>
          <TextField
            id="capture-main"
            data-autofocus
            label="What happened?"
            autoComplete="off"
            maxLength={5000}
            value={draft.main}
            onChange={(e) => set({ main: e.target.value })}
          />
          <TrackerChips value={draft.trackerId} onChange={(trackerId) => set({ trackerId })} />
        </>
      );
    case "task":
      return (
        <>
          <TextField
            id="capture-main"
            data-autofocus
            label="Task"
            autoComplete="off"
            value={draft.main}
            onChange={(e) => set({ main: e.target.value })}
          />
          <div>
            <p className={label}>Starts</p>
            <ChipGroup label="Starts">
              <Chip selected={draft.starts === "today"} onClick={() => set({ starts: "today" })}>
                Today
              </Chip>
              <Chip selected={draft.starts === "tomorrow"} onClick={() => set({ starts: "tomorrow" })}>
                Tomorrow
              </Chip>
              <Chip selected={draft.starts === "pick"} onClick={() => set({ starts: "pick" })}>
                Pick a date
              </Chip>
            </ChipGroup>
            {draft.starts === "pick" && (
              <TextField
                label="Date"
                hideLabel
                type="date"
                className="mt-2"
                value={draft.pickDate}
                onChange={(e) => set({ pickDate: e.target.value })}
              />
            )}
          </div>
          <div>
            <p className={label}>Repeats on</p>
            <DayPicker label="Repeats on" value={draft.repeatDays} onChange={(repeatDays) => set({ repeatDays })} />
          </div>
          <AreaChips value={draft.areaId} onChange={(areaId) => set({ areaId })} />
        </>
      );
    case "pdf":
      return (
        <Panel>
          {draft.fileName && <p className="type-title break-words">{draft.fileName}</p>}
          <p className="type-body-s text-ink-muted">
            Coming in a later phase. For now, share the paper’s link and it’ll be kept.
          </p>
        </Panel>
      );
  }
}

/** Switching type keeps the text in the new type's main field (§3.3); single-line fields get it on one line. */
function switchType(draft: CaptureDraft, type: CaptureType): Partial<CaptureDraft> {
  return { type, main: type === "thought" ? draft.main : draft.main.replace(/\s*\n+\s*/g, " ").trim() };
}

function CaptureForm({ request }: { request: OpenCapture }) {
  const [state, setState] = useState<{ draft: CaptureDraft; restored: boolean } | null>(null);
  const connection = useConnection();
  const offline = connection.laptopReachable === false;

  useEffect(() => {
    let live = true;
    void initialDraft(request).then((initial) => live && setState(initial));
    return () => {
      live = false;
    };
  }, [request]);

  if (!state) return null;
  const { draft, restored } = state;
  const set = (patch: Partial<CaptureDraft>) => setState({ draft: { ...draft, ...patch }, restored });
  const ready = canSave(draft);

  const close = () => {
    void saveDraft(hasContent(draft) ? draft : null);
    closeCapture();
  };

  const save = async () => {
    if (!canSave(draft)) return;
    const undo = await saveCapture(draft);
    await Promise.all([rememberType(draft.type), saveDraft(null)]);
    closeCapture();
    const waiting = await getDB().outbox.count();
    showToast(offline ? `Saved on this phone · ${waiting} waiting to sync` : "Saved", () => void undo());
  };

  return (
    <Sheet
      open
      onClose={close}
      title="Capture"
      caption={draft.source ?? undefined}
      onKeyDown={(event) => {
        if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
          event.preventDefault();
          void save();
        }
      }}
      footer={
        <>
          <p className="type-caption min-w-0 flex-1">
            {offline ? "Saves on this phone · syncs later" : "Saved on this phone first"}
          </p>
          <Button variant="primary" disabled={!ready} onClick={() => void save()}>
            Save
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {offline && (
          <p role="status" className="type-caption">
            {describeConnection(connection).text}
          </p>
        )}
        {restored && <p className="type-caption">Draft restored</p>}
        <ChipGroup label="Capture type">
          {CAPTURE_TYPES.map(({ type, label: name }) => (
            <Chip key={type} selected={draft.type === type} onClick={() => set(switchType(draft, type))}>
              {name}
            </Chip>
          ))}
        </ChipGroup>
        <Fields draft={draft} set={set} />
      </div>
    </Sheet>
  );
}

/** Mount once, in the shell. */
export function CaptureSheet() {
  const request = useCaptureRequest();
  return request ? <CaptureForm key={request.serial} request={request} /> : null;
}
