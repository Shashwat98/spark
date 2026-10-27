/**
 * Proposed logs on Today (P2-21, SCREENS §2.5 and §3 "Quick log", D-087): the companion
 * read a quick log and suggests values, "Guitar · 30 min?". One tap confirms; "Not quite"
 * drops it. Never applied on its own; both work offline, with Undo.
 */

import { useLiveQuery } from "dexie-react-hooks";

import { Button } from "../../components/Button";
import { CompanionMark } from "../../components/icons";
import { getDB } from "../../lib/db";
import { type ProposedLog, confirmLog, dismissLog, proposedLogs } from "../../lib/quickLogs";

const SHOWN = 3;

function ProposedLogCard({ proposal }: { proposal: ProposedLog }) {
  const said = proposal.quickLog?.value_text ? String(proposal.quickLog.value_text) : null;
  return (
    <article
      className="rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3.5"
      aria-label={`Suggested log: ${proposal.label}`}
    >
      <p className="type-caption flex items-start gap-1.5 font-semibold text-accent">
        <span className="-mt-0.5 shrink-0">
          <CompanionMark size={18} />
        </span>
        <span className="min-w-0">{said ? `From your quick log: “${said}”` : "From your quick log"}</span>
      </p>
      <p className="type-companion mt-1.5">{proposal.label}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button className="border-accent! text-accent!" onClick={() => void confirmLog(proposal)}>
          Confirm
        </Button>
        <Button variant="ghost" className="text-ink-muted" onClick={() => void dismissLog(proposal)}>
          Not quite
        </Button>
      </div>
    </article>
  );
}

export function ProposedLogs() {
  const proposals = useLiveQuery(async () => {
    const db = getDB();
    const [events, metrics, trackers] = await Promise.all([
      db.events.where("kind").anyOf("metric_log", "quick_log").toArray(),
      db.metrics.toArray(),
      db.trackers.toArray(),
    ]);
    return proposedLogs(events, metrics, trackers);
  }, []);
  if (!proposals?.length) return null;
  return (
    <section aria-label="Suggested logs" className="mt-6 flex flex-col gap-3">
      {proposals.slice(0, SHOWN).map((p) => (
        <ProposedLogCard key={p.event.id} proposal={p} />
      ))}
    </section>
  );
}
