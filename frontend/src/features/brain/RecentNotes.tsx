/**
 * "Recent" on the Brain tab (P2-14, the owner's choice): the newest notes, ideas and
 * sources on the device, each opening its page, so notes can be reached before the graph
 * exists. Composed from list rows and flagged in DESIGN_REVIEW; the graph (P2-15) takes
 * its place. Works offline.
 */

import { Link } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";

import { useDevState } from "../../app/devState";
import { NodeShape } from "../../components/NodeShape";
import { getDB } from "../../lib/db";
import { typeWord } from "../../lib/notes";
import { timeAgo } from "../../lib/time";

const SHOWN = 20;
const TYPES = new Set(["note", "idea", "source"]);

export function RecentNotes() {
  const dev = useDevState();
  const nodes = useLiveQuery(
    async () =>
      (await getDB().nodes.toArray())
        .filter((n) => TYPES.has(String(n.type)) && !n.deleted_at && n.status === "active")
        .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
        .slice(0, SHOWN),
    [],
  );
  if (!nodes || nodes.length === 0 || dev === "empty") return null;
  return (
    <section aria-labelledby="recent-heading" className="mt-8">
      <h2 id="recent-heading" className="type-title mb-1">
        Recent
      </h2>
      <ul aria-label="Recent notes">
        {nodes.map((node) => (
          <li key={node.id} className="border-b border-line last:border-b-0">
            <Link
              to="/note/$noteId"
              params={{ noteId: node.id }}
              className="flex min-h-[52px] items-center gap-3 rounded-s py-2"
            >
              <NodeShape type={String(node.type)} className="text-ink-muted" />
              <span className="min-w-0 flex-1">
                <span className="type-body block break-words">{String(node.title)}</span>
                <span className="type-caption block">
                  {typeWord(node.type)} · {timeAgo(node.created_at)}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
