/**
 * The journal (P2-17, SCREENS §9.1–9.2, D-083). Everything is on the device first, so
 * writing works offline; entries sync like any capture and are private by default.
 *
 * - The list: "Journal" + Write (the primary pill); entries grouped by week ("This week",
 *   "Last week", then months), each row the date and time and its first two lines.
 * - The editor (`/journal/$entryId`): back link and the date and time, then the entry in
 *   Fraunces 20 with no tab bar and no toolbar; "{n} words · saved" at the bottom.
 * - Think with me (P2-19, D-085): the list's prompt starts a new entry in it; in an entry,
 *   the Write / Think with me toggle and the bar's button switch to it (?think=1).
 * - Distill (P2-20, D-086): the bar's Distill asks the laptop (a synced event, so it waits
 *   when offline); proposals show as a dashed panel on the entry and in the Distill sheet.
 *   Rows say "{n} notes kept", "Thought it through with Spark" or "Not distilled".
 */

import { Link, useNavigate, useParams, useSearch } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useMemo, useState } from "react";

import { useConnection, useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { EmptyState } from "../../components/EmptyState";
import { CompanionMark, Icon } from "../../components/icons";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { StatusPill } from "../../components/StatusPill";
import { aiUnavailableReason, laptopUnavailableReason } from "../../lib/connection";
import { type SyncRow, getDB } from "../../lib/db";
import {
  type DistillInputs,
  type DistillState,
  distillInputs,
  distillState,
  entryMeta,
  proposalsLine,
  requestDistill,
} from "../../lib/distill";
import { createEntry, groupEntries, preview, whenOf } from "../../lib/journal";
import { getSyncEngine } from "../../lib/sync";
import { hasThinking } from "../../lib/think";
import { showToast } from "../../lib/toast";
import { CaptureButton } from "../capture/CaptureButton";
import { NoteEditor } from "../note/NoteEditor";
import type { EntrySearch } from "./search";
import { DistillSheet } from "./DistillSheet";
import { ThinkWithMe } from "./ThinkWithMe";

// How often the open sheet syncs while the laptop distils the entry.
const DISTILL_SYNC_MS = 3000;
const ACCENT_OUTLINE = "border-accent! text-accent! disabled:opacity-60";

function WriteButton() {
  const navigate = useNavigate();
  return (
    <Button
      variant="primary"
      onClick={async () => {
        const entry = await createEntry();
        void navigate({ to: "/journal/$entryId", params: { entryId: entry.id } });
      }}
    >
      Write
    </Button>
  );
}

/** "Something on your mind?" (SCREENS §9.1): a new entry that opens in Think with me. */
function ThinkPrompt() {
  const navigate = useNavigate();
  return (
    <Panel className="mb-6 flex flex-wrap items-center gap-x-3 gap-y-2">
      <span className="flex min-w-0 flex-1 basis-56 items-start gap-2">
        <span className="mt-0.5 shrink-0 text-accent">
          <CompanionMark size={20} />
        </span>
        <span className="type-companion text-[1.0625rem]">Something on your mind? I can ask the questions.</span>
      </span>
      <Button
        className={ACCENT_OUTLINE}
        onClick={async () => {
          const entry = await createEntry();
          void navigate({ to: "/journal/$entryId", params: { entryId: entry.id }, search: { think: 1 } });
        }}
      >
        Think with me
      </Button>
    </Panel>
  );
}

/** Proposals waiting on the entry, or a request the laptop hasn't answered (SCREENS §9.4). */
function ProposalsWaiting({
  state,
  entry,
  offline,
  onOpen,
}: {
  state: DistillState;
  entry: SyncRow;
  offline: boolean;
  onOpen: () => void;
}) {
  const count = state.proposals.length;
  const line =
    count > 0
      ? proposalsLine(count, entry.created_at)
      : offline
        ? "I’ll distill this when the laptop’s back."
        : "Reading this entry for things worth keeping…";
  return (
    <div className="mb-5 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3">
      <span className="flex min-w-0 flex-1 basis-56 items-start gap-2">
        <span className="mt-0.5 shrink-0 text-accent">
          <CompanionMark size={20} />
        </span>
        <span className="type-companion text-[1.0625rem]">{line}</span>
      </span>
      {count > 0 && (
        <Button className={ACCENT_OUTLINE} onClick={onOpen}>
          Review
        </Button>
      )}
    </div>
  );
}

function RowMeta({ entry, inputs }: { entry: SyncRow; inputs: DistillInputs }) {
  const state = distillState(entry, inputs.nodes, inputs.edges, inputs.events);
  const text = entryMeta(state, hasThinking(entry.body));
  return text ? <span className="type-caption mt-1 block">{text}</span> : null;
}

export function JournalPage() {
  const dev = useDevState();
  const connection = useConnection();
  const data = useLiveQuery(async () => {
    const nodes = await getDB().nodes.where("type").equals("journal_entry").toArray();
    return { nodes, inputs: await distillInputs(nodes.map((n) => n.id)) };
  }, []);
  const groups = useMemo(() => groupEntries(data?.nodes ?? []), [data]);

  if (data === undefined) return null; // the device store answers within a frame
  const { inputs } = data;
  const empty = dev === "empty" || groups.length === 0;
  // Hidden while the laptop is offline: Write always works (SCREENS §9.1, D-066).
  const prompt = !laptopUnavailableReason(connection);

  return (
    <>
      {/* Write is the screen's primary (SCREENS §9.1); the capture "+" too on phones (§3.1). */}
      <ScreenHeader
        title="Journal"
        actions={
          <div className="flex items-center gap-2">
            <CaptureButton className="lg:hidden" />
            <WriteButton />
          </div>
        }
      />
      {prompt && <ThinkPrompt />}
      {empty ? (
        <EmptyState
          illustration="tuft-and-moon"
          title="Nothing written yet."
          body="A calm place to think out loud. Write as much or as little as you like."
          action={<WriteButton />}
        />
      ) : (
        groups.map((group) => (
          <section key={group.heading} aria-labelledby={`week-${group.heading}`} className="mb-6">
            <h2 id={`week-${group.heading}`} className="type-caption mb-1">
              {group.heading}
            </h2>
            <ul aria-label={group.heading}>
              {group.entries.map((entry) => (
                <li key={entry.id} className="border-b border-line last:border-b-0">
                  <Link
                    to="/journal/$entryId"
                    params={{ entryId: entry.id }}
                    className="block min-h-[72px] rounded-s py-3"
                  >
                    <span className="type-caption block">{whenOf(entry)}</span>
                    {preview(entry.body) ? (
                      <span className="journal-preview mt-0.5 block text-ink">{preview(entry.body)}</span>
                    ) : (
                      <span className="journal-preview mt-0.5 block text-ink-muted">Nothing written yet.</span>
                    )}
                    <RowMeta entry={entry} inputs={inputs} />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))
      )}
    </>
  );
}

export function EntryPage() {
  const { entryId } = useParams({ from: "/journal/$entryId" });
  const { think } = useSearch({ from: "/journal/$entryId" });
  const navigate = useNavigate();
  const connection = useConnection();
  const away = aiUnavailableReason(connection);
  const offline = laptopUnavailableReason(connection);
  const thinking = think === 1;
  const [sheet, setSheet] = useState(false);
  const setThinking = (on: boolean) =>
    void navigate({
      to: "/journal/$entryId",
      params: { entryId },
      search: (prev: EntrySearch) => ({ ...prev, think: on ? (1 as const) : undefined }),
      replace: true,
    });
  const data = useLiveQuery(async () => {
    const db = getDB();
    const [entry, titles] = await Promise.all([
      db.nodes.get(entryId),
      db.nodes.toArray().then((all) =>
        all
          .filter((n) => n.id !== entryId && !n.deleted_at && n.status !== "suggested" && n.type !== "journal_entry")
          .map((n) => String(n.title))
          .filter(Boolean),
      ),
    ]);
    return { entry, titles, inputs: await distillInputs([entryId]) };
  }, [entryId]);
  const pending = data?.entry ? distillState(data.entry, data.inputs.nodes, data.inputs.edges, data.inputs.events).pending : false;

  // While the sheet waits for the laptop's answer, sync every few seconds to bring it in.
  useEffect(() => {
    if (!sheet || !pending || offline) return;
    const timer = setInterval(() => void getSyncEngine().syncNow(), DISTILL_SYNC_MS);
    return () => clearInterval(timer);
  }, [sheet, pending, offline]);

  if (data === undefined) return null;
  const { entry, titles, inputs } = data;
  const state = entry ? distillState(entry, inputs.nodes, inputs.edges, inputs.events) : null;

  const distill = async () => {
    if (!entry) return;
    if (!state?.pending) await requestDistill(entry.id);
    if (offline) {
      showToast("I’ll distill this when the laptop’s back");
      return;
    }
    setSheet(true);
    void getSyncEngine().syncNow();
  };

  return (
    <article className="mx-auto max-w-[680px] pb-32">
      <div className="flex flex-wrap items-center justify-between gap-x-3 pb-4 pt-[22px] lg:pt-10">
        <Link to="/journal" className="type-meta -ml-1 inline-flex min-h-tap items-center gap-1 pr-2">
          <Icon name="chevron" size={18} className="rotate-180" />
          Journal
        </Link>
        {/* The date is the entry's title (D-083), so it is the page's heading. */}
        {entry && <h1 className="type-meta">{whenOf(entry)}</h1>}
      </div>
      {!entry || entry.deleted_at ? (
        <EmptyState
          illustration="tuft-and-moon"
          title="This entry isn’t here any more."
          body="It may have been deleted on another device."
          action={
            <Link to="/journal" className="type-body underline underline-offset-4">
              Back to Journal
            </Link>
          }
        />
      ) : (
        <>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <StatusPill />
            {/* The Write / Think with me toggle (SCREENS §9.3). */}
            <ChipGroup label="Write or think with Spark">
              <Chip selected={!thinking} onClick={() => setThinking(false)}>
                Write
              </Chip>
              <Chip selected={thinking} disabled={!thinking && Boolean(away)} onClick={() => setThinking(true)}>
                Think with me
              </Chip>
            </ChipGroup>
          </div>
          {state && !thinking && (state.proposals.length > 0 || state.pending) && (
            <ProposalsWaiting state={state} entry={entry} offline={Boolean(offline)} onOpen={() => setSheet(true)} />
          )}
          {thinking ? (
            <ThinkWithMe
              key={entry.id}
              entryId={entry.id}
              onDone={() => setThinking(false)}
              onDistill={() => {
                setThinking(false);
                void distill();
              }}
            />
          ) : (
            <NoteEditor
              key={entry.id}
              nodeId={entry.id}
              initial={String(entry.body ?? "")}
              titles={titles}
              journal
              action={
                <span className="flex flex-1 items-center justify-end gap-2">
                  {/* Offline, Think with me shows disabled in the toggle; the bar keeps Distill. */}
                  {!offline && (
                    <Button
                      className={`whitespace-nowrap px-4! ${ACCENT_OUTLINE}`}
                      disabled={Boolean(away)}
                      title={away ?? undefined}
                      onClick={() => setThinking(true)}
                    >
                      Think with me
                    </Button>
                  )}
                  <Button className={`whitespace-nowrap px-4! ${ACCENT_OUTLINE}`} onClick={() => void distill()}>
                    {offline ? "Distill when the laptop’s back" : "Distill"}
                  </Button>
                </span>
              }
            />
          )}
          {state && <DistillSheet open={sheet} onClose={() => setSheet(false)} entry={entry} state={state} />}
        </>
      )}
    </article>
  );
}
