/**
 * Quick capture (SCREENS.md §3): get anything into Spark in one motion, from anywhere,
 * even offline. One sheet for the whole app (mounted in the shell): thought, link, PDF,
 * quick log and task. A link's preview comes from the laptop while it's reachable (P2-07,
 * D-073). A PDF is kept on the device until it uploads, and a link to a paper or a PDF
 * offers "Also save the PDF" (P2-09, D-075); both work offline.
 * Companion suggestions and "Suggest a time" need the laptop's AI, so they're absent until
 * their tickets rather than shown as false promises.
 */

import { useEffect, useRef, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { DayPicker } from "../../components/DayPicker";
import { CompanionMark } from "../../components/icons";
import { TextArea, TextField } from "../../components/Input";
import { Panel } from "../../components/Panel";
import { Sheet } from "../../components/Sheet";
import { Switch } from "../../components/Switch";
import { TimeField } from "../../components/TimeField";
import { describeConnection } from "../../lib/connection";
import { getDB } from "../../lib/db";
import { MAX_FILE_BYTES, fileFacts, waitingFiles } from "../../lib/files";
import { type LinkPreview, previewLines, useLinkPreview } from "../../lib/linkPreview";
import { relatedQuery, useRelated } from "../../lib/related";
import { showToast } from "../../lib/toast";
import { useStructure } from "../track/data";
import { CAPTURE_TYPES, type CaptureType, linkHasPdf, normaliseUrl } from "./rules";
import { canSave, saveCapture } from "./save";
import {
  type CaptureDraft,
  type OpenCapture,
  closeCapture,
  hasContent,
  initialDraft,
  rememberType,
  saveDraft,
  stageFile,
  useCaptureRequest,
} from "./store";

const label = "type-meta mb-1.5 block";

/** Title, source and year: the laptop's when it's reachable, else the shared title and domain. */
function LinkPreviewCard({ url, sharedTitle, preview }: { url: string; sharedTitle: string | null; preview?: LinkPreview }) {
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
    case "link":
      return <LinkFields draft={draft} set={set} />;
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
          <TimeField id="capture-time" label="Time (optional)" value={draft.time} onChange={(time) => set({ time })} />
          <div>
            <p className={label}>Repeats on</p>
            <DayPicker label="Repeats on" value={draft.repeatDays} onChange={(repeatDays) => set({ repeatDays })} />
          </div>
          <AreaChips value={draft.areaId} onChange={(areaId) => set({ areaId })} />
        </>
      );
    case "pdf":
      return <PdfFields draft={draft} set={set} />;
  }
}

function LinkFields({ draft, set }: { draft: CaptureDraft; set: (patch: Partial<CaptureDraft>) => void }) {
  const connection = useConnection();
  const url = normaliseUrl(draft.main);
  const preview = useLinkPreview(url, connection.laptopReachable === true && !connection.signedOut);
  // "Shown only when a PDF exists" (SCREENS §3.3): an arXiv paper, a .pdf address, or a
  // page the laptop found to be a PDF. Checked by default; the laptop fetches it later.
  const hasPdf = url !== null && (linkHasPdf(url) || preview?.pdf === true);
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
      {url && <LinkPreviewCard url={url} sharedTitle={draft.title} preview={preview} />}
      {hasPdf && <Switch label="Also save the PDF" checked={draft.savePdf ?? true} onChange={(savePdf) => set({ savePdf })} />}
      <TextArea label="Note (optional)" value={draft.note} onChange={(e) => set({ note: e.target.value })} rows={3} />
      <AreaChips value={draft.areaId} onChange={(areaId) => set({ areaId })} />
    </>
  );
}

/** The PDF type (SCREENS §3.3): the file's name and page count; kept on this device until it syncs. */
function PdfFields({ draft, set }: { draft: CaptureDraft; set: (patch: Partial<CaptureDraft>) => void }) {
  const picker = useRef<HTMLInputElement>(null);
  const file = draft.file;
  const tooBig = file !== null && file.size > MAX_FILE_BYTES;
  const pick = async (chosen: File | undefined) => {
    if (chosen) set({ file: await stageFile(chosen, chosen.name), fileName: chosen.name, title: null });
  };
  return (
    <>
      {tooBig && (
        <p role="status" className="type-body-s text-ink-muted">
          This PDF is over 50 MB, so it can’t be kept. Saving its link works instead.
        </p>
      )}
      {file && !tooBig && (
        <Panel>
          <p className="type-title break-words">{file.name}</p>
          <p className="type-caption mt-0.5">{fileFacts(file.size, file.pages)}</p>
        </Panel>
      )}
      {!file && draft.fileName && (
        <p className="type-body-s text-ink-muted">“{draft.fileName}” didn’t come through. Choose it here instead.</p>
      )}
      <input
        ref={picker}
        type="file"
        accept="application/pdf,.pdf"
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(e) => void pick(e.target.files?.[0])}
      />
      <div>
        <Button data-autofocus onClick={() => picker.current?.click()}>
          {file ? "Choose another PDF" : "Choose a PDF"}
        </Button>
      </div>
      <TextArea label="Note (optional)" value={draft.note} onChange={(e) => set({ note: e.target.value })} rows={3} />
      <AreaChips value={draft.areaId} onChange={(areaId) => set({ areaId })} />
    </>
  );
}

/** Switching type keeps the text in the new type's main field (§3.3); single-line fields get it on one line. */
function switchType(draft: CaptureDraft, type: CaptureType): Partial<CaptureDraft> {
  return { type, main: type === "thought" ? draft.main : draft.main.replace(/\s*\n+\s*/g, " ").trim() };
}

/**
 * "Link it to these?" (SCREENS §3.5, P2-21): dashed accent chips for up to 3 related ideas,
 * topics or papers. A tapped chip turns solid: it becomes a link when the capture is saved.
 * Only while the laptop is reachable; absent offline, with no placeholder.
 */
function RelatedPanel({ draft, set }: { draft: CaptureDraft; set: (patch: Partial<CaptureDraft>) => void }) {
  const connection = useConnection();
  const reachable = connection.laptopReachable === true && !connection.signedOut;
  const query = relatedQuery(draft.type, draft.main, draft.title);
  const found = useRelated(query, reachable, draft.type === "link");
  const chosen = draft.links ?? [];
  const shown = [...chosen, ...found.filter((r) => !chosen.some((c) => c.id === r.id))];
  if (!reachable || shown.length === 0) return null;
  const toggle = (item: { id: string; title: string }) =>
    set({
      links: chosen.some((c) => c.id === item.id)
        ? chosen.filter((c) => c.id !== item.id)
        : [...chosen, { id: item.id, title: item.title }],
    });
  return (
    <section aria-label="Link it to these?" className="rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3">
      <p className="type-caption flex items-center gap-1.5 font-semibold text-accent">
        <CompanionMark size={18} />
        Link it to these?
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        {shown.map((item) =>
          chosen.some((c) => c.id === item.id) ? (
            <Chip key={item.id} selected onClick={() => toggle(item)}>
              {item.title}
            </Chip>
          ) : (
            <Chip key={item.id} suggested aria-label={`Link to ${item.title}`} onClick={() => toggle(item)}>
              + {item.title}
            </Chip>
          ),
        )}
      </div>
    </section>
  );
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
  // Functional, so a patch that arrives after an await (a picked file) keeps what was typed meanwhile.
  const set = (patch: Partial<CaptureDraft>) => setState((s) => s && { draft: { ...s.draft, ...patch }, restored: s.restored });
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
    const waiting = (await getDB().outbox.count()) + (await waitingFiles(getDB())); // as the pill counts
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
        {(draft.type === "thought" || draft.type === "link") && <RelatedPanel draft={draft} set={set} />}
      </div>
    </Sheet>
  );
}

/** Mount once, in the shell. */
export function CaptureSheet() {
  const request = useCaptureRequest();
  return request ? <CaptureForm key={request.serial} request={request} /> : null;
}
