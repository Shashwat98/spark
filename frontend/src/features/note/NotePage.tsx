/**
 * The note / idea page (P2-14, SCREENS §6; D-080). Reads and writes only the device's
 * store, so all of it works offline: the body, the research form (ideas), suggested links,
 * and everything linked to it, both ways.
 *
 * 1. Top bar: back (to where you came from, else Brain) · Edit / Done · ⋯ menu.
 * 2. Meta caption: type shape · type · area · "added 12 Oct".
 * 3. Title (Fraunces 28).
 * 4. Body: rendered Markdown with [[wikilinks]], or the text area in edit mode.
 *    A source adds its site, year and authors, its summary and "Open ↗".
 * 5. Research form (ideas). 6. Suggested · n. 7. Linked · n.
 *
 * Sources and every other type open here too (the owner's choice), composed and flagged.
 */

import { Link, useNavigate, useParams, useRouter, useSearch } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { useMemo, useState } from "react";

import { useDevState } from "../../app/devState";
import { Button, IconButton } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { Icon } from "../../components/icons";
import { NodeShape } from "../../components/NodeShape";
import { StatusPill } from "../../components/StatusPill";
import { getDB } from "../../lib/db";
import { bodyWithoutTitle, linkedGroups, metaCaption, sourceLine, suggestionsFor, titleMap } from "../../lib/notes";
import { LinkedSection } from "./LinkedSection";
import { NoteBody } from "./NoteBody";
import { NoteEditor } from "./NoteEditor";
import { NoteMenu } from "./NoteMenu";
import { ResearchFormPanel } from "./ResearchFormPanel";
import { SuggestionCard } from "./SuggestionCard";

function useNoteData(noteId: string) {
  return useLiveQuery(async () => {
    const db = getDB();
    const node = await db.nodes.get(noteId);
    const [outgoing, incoming, nodes, areas] = await Promise.all([
      db.edges.where("src").equals(noteId).toArray(),
      db.edges.where("dst").equals(noteId).toArray(),
      db.nodes.toArray(),
      db.areas.toArray(),
    ]);
    return { node, edges: [...outgoing, ...incoming], nodes, areas };
  }, [noteId]);
}

export function NotePage() {
  const { noteId } = useParams({ from: "/note/$noteId" });
  const { edit } = useSearch({ from: "/note/$noteId" });
  const navigate = useNavigate({ from: "/note/$noteId" });
  const router = useRouter();
  const dev = useDevState();
  const data = useNoteData(noteId);
  const [menu, setMenu] = useState(false);
  const editing = edit === 1;

  const byId = useMemo(() => new Map((data?.nodes ?? []).map((n) => [n.id, n])), [data?.nodes]);
  const resolved = useMemo(() => titleMap(data?.nodes ?? [], noteId), [data?.nodes, noteId]);
  const titles = useMemo(
    () =>
      (data?.nodes ?? [])
        .filter((n) => n.id !== noteId && !n.deleted_at && n.status !== "suggested")
        .map((n) => String(n.title))
        .filter(Boolean),
    [data?.nodes, noteId],
  );

  const back = () => (window.history.length > 1 ? router.history.back() : void navigate({ to: "/brain" }));
  const setEditing = (on: boolean) => void navigate({ search: on ? { edit: 1 } : {}, replace: true });

  if (data === undefined) return null; // the device store answers within a frame
  const node = data.node;
  if (!node || node.deleted_at || dev === "empty") {
    return (
      <>
        <TopBar onBack={back} />
        <EmptyState
          illustration="pebble-and-sapling"
          title="This note isn’t here any more."
          body="It may have been deleted on another device."
          action={
            <Link to="/brain" className="type-body underline underline-offset-4">
              Back to Brain
            </Link>
          }
        />
      </>
    );
  }

  const area = data.areas.find((a) => a.id === node.area_id && !a.deleted_at);
  const meta = (node.metadata ?? {}) as Record<string, unknown>;
  const source = node.type === "source";
  const summary = typeof meta.summary === "string" ? meta.summary : null;
  const suggested = suggestionsFor(noteId, data.edges, byId);
  const groups = linkedGroups(noteId, data.edges, byId);

  return (
    <article className="mx-auto max-w-[680px] pb-10">
      <TopBar onBack={back}>
        <Button variant="ghost" onClick={() => setEditing(!editing)}>
          {editing ? "Done" : "Edit"}
        </Button>
        <IconButton icon="more" label="More actions" variant="plain" onClick={() => setMenu(true)} />
      </TopBar>

      <p className="type-meta flex items-center gap-1.5">
        <NodeShape type={String(node.type)} />
        {metaCaption(node, area ? String(area.name) : null)}
      </p>
      <h1 className="type-page mt-1 break-words">{String(node.title)}</h1>
      <StatusPill className="mt-3" />

      {source && (
        <div className="mt-4 space-y-1">
          {sourceLine(node) && <p className="type-meta">{sourceLine(node)}</p>}
          {node.source_url ? (
            <a
              href={String(node.source_url)}
              target="_blank"
              rel="noopener noreferrer"
              className="type-body inline-flex min-h-tap items-center underline underline-offset-4"
            >
              Open ↗
            </a>
          ) : null}
          {summary && <p className="type-body-s text-ink-muted">{summary}</p>}
        </div>
      )}

      <div className="mt-6">
        {editing ? (
          <NoteEditor key={noteId} nodeId={noteId} initial={String(node.body ?? "")} titles={titles} />
        ) : node.body ? (
          <NoteBody body={bodyWithoutTitle(String(node.body), node.title)} resolved={resolved} />
        ) : (
          <button
            type="button"
            className="type-journal min-h-tap text-left text-ink-muted"
            onClick={() => setEditing(true)}
          >
            Nothing written yet. Tap to write.
          </button>
        )}
      </div>

      {node.type === "idea" && (
        <div className="mt-8">
          <ResearchFormPanel node={node} />
        </div>
      )}

      {suggested.length > 0 && (
        <section aria-labelledby="suggested-heading" className="mt-8">
          <h2 id="suggested-heading" className="type-title mb-2">
            Suggested · {suggested.length}
          </h2>
          <div className="space-y-2">
            {suggested.map((s) => (
              <SuggestionCard key={s.edge.id} suggestion={s} />
            ))}
          </div>
        </section>
      )}

      <LinkedSection node={node} groups={groups} allNodes={data.nodes} />

      <NoteMenu node={node} open={menu} onClose={() => setMenu(false)} onDeleted={back} />
    </article>
  );
}

function TopBar({ onBack, children }: { onBack: () => void; children?: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-2 pb-4 pt-[22px] lg:pt-10">
      <button type="button" onClick={onBack} className="type-meta -ml-1 inline-flex min-h-tap items-center gap-1 pr-2">
        <Icon name="chevron" size={18} className="rotate-180" />
        Back
      </button>
      <div className="flex items-center gap-1">{children}</div>
    </div>
  );
}
