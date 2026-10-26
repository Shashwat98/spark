/**
 * Linked · n (SCREENS §6.2 item 7, §4.8 item 5): everything linked to the page, both ways,
 * grouped by type. A row made by a [[link]] in this page's text says "mentioned in the
 * text"; one from another page's text says "mentions this". Journal rows quote their
 * first line in Fraunces. Hand-made and kept links can be unlinked (Undo); mentions belong
 * to the text. "Link to…" links the page to another by hand. All of it works offline.
 */

import { Link } from "@tanstack/react-router";
import { useMemo, useState } from "react";

import { Button } from "../../components/Button";
import { TextField } from "../../components/Input";
import { NodeShape } from "../../components/NodeShape";
import { Sheet } from "../../components/Sheet";
import type { SyncRow } from "../../lib/db";
import { linkNodes, unlink } from "../../lib/links";
import { type LinkedGroup, typeWord } from "../../lib/notes";
import { restore } from "../../lib/repo";
import { showToast } from "../../lib/toast";
import { normaliseTitle } from "../../lib/wikilinks";

function firstLine(text: unknown): string {
  return String(text ?? "").split("\n").find((l) => l.trim())?.trim() ?? "";
}

function LinkSheet({
  open,
  onClose,
  node,
  candidates,
}: {
  open: boolean;
  onClose: () => void;
  node: SyncRow;
  candidates: SyncRow[];
}) {
  const [query, setQuery] = useState("");
  const key = normaliseTitle(query);
  const shown = candidates.filter((c) => !key || normaliseTitle(String(c.title)).includes(key)).slice(0, 8);
  return (
    <Sheet open={open} onClose={onClose} title="Link to…">
      <TextField label="Find a note" value={query} autoFocus onChange={(e) => setQuery(e.target.value)} />
      <ul className="mt-3" aria-label="Notes to link">
        {shown.map((c) => (
          <li key={c.id} className="border-b border-line last:border-b-0">
            <button
              type="button"
              className="flex min-h-[52px] w-full items-center gap-3 py-2 text-left"
              onClick={async () => {
                const edge = await linkNodes(node.id, c.id);
                onClose();
                setQuery("");
                showToast("Linked", () => void unlink(edge.id));
              }}
            >
              <NodeShape type={String(c.type)} className="text-ink-muted" />
              <span className="type-body min-w-0 flex-1 break-words">{String(c.title)}</span>
              <span className="type-caption">{typeWord(c.type)}</span>
            </button>
          </li>
        ))}
        {shown.length === 0 && <li className="type-body-s py-3 text-ink-muted">No notes match that.</li>}
      </ul>
    </Sheet>
  );
}

export function LinkedSection({
  node,
  groups,
  allNodes,
}: {
  node: SyncRow;
  groups: LinkedGroup[];
  allNodes: SyncRow[];
}) {
  const [linking, setLinking] = useState(false);
  const count = groups.reduce((n, g) => n + g.rows.length, 0);
  const linkedIds = useMemo(() => new Set(groups.flatMap((g) => g.rows.map((r) => r.other.id))), [groups]);
  const candidates = useMemo(
    () =>
      allNodes
        .filter((n) => n.id !== node.id && !n.deleted_at && n.status === "active" && !linkedIds.has(n.id))
        .sort((a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at)),
    [allNodes, node.id, linkedIds],
  );

  return (
    <section aria-labelledby="linked-heading" className="mt-8">
      <div className="mb-2 flex items-center justify-between gap-3">
        <h2 id="linked-heading" className="type-title">
          Linked · {count}
        </h2>
        <Button variant="ghost" onClick={() => setLinking(true)}>
          Link to…
        </Button>
      </div>
      {count === 0 && <p className="type-body-s text-ink-muted">Nothing linked yet.</p>}
      {groups.map((group) => (
        <div key={group.type} className="mt-3">
          <h3 className="type-caption mb-1">{group.heading}</h3>
          <ul aria-label={group.heading}>
            {group.rows.map((row) => (
              <li key={row.edgeId} className="flex min-h-[52px] items-center gap-3 border-b border-line last:border-b-0">
                <Link
                  to="/note/$noteId"
                  params={{ noteId: row.other.id }}
                  className="flex min-h-[52px] min-w-0 flex-1 items-center gap-3 rounded-s py-2"
                >
                  <NodeShape type={String(row.other.type)} className="text-ink-muted" />
                  <span className="min-w-0">
                    <span className="type-body block break-words">{String(row.other.title)}</span>
                    {row.other.type === "journal_entry" && firstLine(row.other.body) ? (
                      <span className="type-journal block truncate text-ink-muted">{firstLine(row.other.body)}</span>
                    ) : null}
                    {row.how && <span className="type-caption block">{row.how}</span>}
                  </span>
                </Link>
                {row.canUnlink && (
                  <Button
                    variant="ghost"
                    className="type-body-s shrink-0"
                    aria-label={`Unlink ${String(row.other.title)}`}
                    onClick={async () => {
                      await unlink(row.edgeId);
                      showToast("Unlinked", () => void restore("edges", row.edgeId));
                    }}
                  >
                    Unlink
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </div>
      ))}
      <LinkSheet open={linking} onClose={() => setLinking(false)} node={node} candidates={candidates} />
    </section>
  );
}
