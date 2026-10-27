/**
 * The journal (P2-17, SCREENS §9.1–9.2, D-083). Everything is on the device first, so
 * writing works offline; entries sync like any capture and are private by default.
 *
 * - The list: "Journal" + Write (the primary pill); entries grouped by week ("This week",
 *   "Last week", then months), each row the date and time and its first two lines.
 * - The editor (`/journal/$entryId`): back link and the date and time, then the entry in
 *   Fraunces 20 with no tab bar and no toolbar; "{n} words · saved" at the bottom.
 * - Think with me and Distill come with P2-19 and P2-20 (the owner's choice: nothing on
 *   screen that doesn't work yet).
 */

import { Link, useNavigate, useParams } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { useMemo } from "react";

import { useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { Icon } from "../../components/icons";
import { ScreenHeader } from "../../components/ScreenHeader";
import { StatusPill } from "../../components/StatusPill";
import { getDB } from "../../lib/db";
import { createEntry, entryWhen, groupEntries, preview } from "../../lib/journal";
import { CaptureButton } from "../capture/CaptureButton";
import { NoteEditor } from "../note/NoteEditor";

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

export function JournalPage() {
  const dev = useDevState();
  const nodes = useLiveQuery(() => getDB().nodes.where("type").equals("journal_entry").toArray(), []);
  const groups = useMemo(() => groupEntries(nodes ?? []), [nodes]);

  if (nodes === undefined) return null; // the device store answers within a frame
  const empty = dev === "empty" || groups.length === 0;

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
                    <span className="type-caption block">{entryWhen(entry.created_at)}</span>
                    {preview(entry.body) ? (
                      <span className="journal-preview mt-0.5 block text-ink">{preview(entry.body)}</span>
                    ) : (
                      <span className="journal-preview mt-0.5 block text-ink-muted">Nothing written yet.</span>
                    )}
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
    return { entry, titles };
  }, [entryId]);

  if (data === undefined) return null;
  const { entry, titles } = data;

  return (
    <article className="mx-auto max-w-[680px] pb-24">
      <div className="flex flex-wrap items-center justify-between gap-x-3 pb-4 pt-[22px] lg:pt-10">
        <Link to="/journal" className="type-meta -ml-1 inline-flex min-h-tap items-center gap-1 pr-2">
          <Icon name="chevron" size={18} className="rotate-180" />
          Journal
        </Link>
        {entry && <p className="type-meta">{entryWhen(entry.created_at)}</p>}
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
          <StatusPill className="mb-4" />
          <NoteEditor key={entry.id} nodeId={entry.id} initial={String(entry.body ?? "")} titles={titles} journal />
        </>
      )}
    </article>
  );
}
