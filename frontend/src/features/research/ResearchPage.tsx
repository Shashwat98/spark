/**
 * Research matches (P2-16, SCREENS §5; D-079, D-082): papers the nightly radar found for
 * your ideas, each with the companion's reason, to keep or drop in a tap. Everything reads
 * the device, so the list, Keep and Dismiss work offline (queued, with Undo).
 *
 * 1. Back link "Brain", title "Research", caption "New papers related to your ideas ·
 *    checked overnight" (offline: "Last checked 14 Oct · new matches when the laptop's back").
 * 2. Filters: New · n (default), Kept, All ideas ▾.
 * 3. Match cards (a companion proposal: dashed accent on --surface): source line, title,
 *    authors, then "Matches your idea", the idea and the reason; Keep · Dismiss · Open ↗.
 * 4. The end line.
 */

import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { useConnection, useDevState } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { EmptyState } from "../../components/EmptyState";
import { CompanionMark, Icon } from "../../components/icons";
import { NodeShape } from "../../components/NodeShape";
import { Sheet } from "../../components/Sheet";
import { StatusPill } from "../../components/StatusPill";
import { laptopUnavailableReason } from "../../lib/connection";
import { fetchRadarStatus } from "../../lib/radar";
import {
  type ResearchMatch,
  authorsLine,
  dismissMatch,
  keepMatch,
  lastCheck,
  paperSource,
  rememberCheck,
  researchCaption,
} from "../../lib/research";
import { openCapture } from "../capture/store";
import { useResearchMatches } from "./useResearch";

type View = "new" | "kept";

const LEAVE_MS = 260;

/** Whether this device has any connection at all (Open ↗ needs one). */
function useOnline(): boolean {
  return useSyncExternalStore(
    (notify) => {
      window.addEventListener("online", notify);
      window.addEventListener("offline", notify);
      return () => {
        window.removeEventListener("online", notify);
        window.removeEventListener("offline", notify);
      };
    },
    () => navigator.onLine,
  );
}

export function ResearchPage() {
  const dev = useDevState();
  const connection = useConnection();
  const offline = laptopUnavailableReason(connection) !== null;
  const data = useResearchMatches();
  const [view, setView] = useState<View>("new");
  const [ideaId, setIdeaId] = useState<string | null>(null);
  const [picking, setPicking] = useState(false);

  const status = useQuery({
    queryKey: ["radar"],
    queryFn: fetchRadarStatus,
    enabled: !offline && !connection.signedOut,
    retry: false,
  });
  useEffect(() => rememberCheck(status.data), [status.data]);
  const check = status.data?.last_run_at
    ? { at: status.data.last_run_at, trigger: status.data.trigger ?? null }
    : lastCheck();

  const all = useMemo(() => (dev === "empty" ? [] : (data?.matches ?? [])), [data, dev]);
  const ideas = useMemo(() => {
    const seen = new Map<string, string>();
    for (const m of all) if (m.state !== "dismissed") seen.set(m.idea.id, String(m.idea.title));
    return [...seen.entries()].sort((a, b) => a[1].localeCompare(b[1]));
  }, [all]);
  const fresh = all.filter((m) => m.state === "new");
  const shown = all.filter((m) => m.state === view && (!ideaId || m.idea.id === ideaId));
  const ideaName = ideas.find(([id]) => id === ideaId)?.[1];

  if (data === undefined) return null; // the device store answers within a frame

  return (
    <>
      <header className="pb-5 pt-[22px] lg:pt-10">
        <Link to="/brain" className="type-meta -ml-1 mb-2 inline-flex min-h-tap items-center gap-1 pr-2">
          <Icon name="chevron" size={18} className="rotate-180" />
          Brain
        </Link>
        <h1 className="type-display text-[1.875rem]">Research</h1>
        <p className="type-meta mt-1">{researchCaption(check, offline)}</p>
        <StatusPill className="mt-3" />
      </header>

      {data.ideas === 0 && dev !== "empty" ? (
        <EmptyState
          illustration="pebble-and-sapling"
          title="No ideas yet."
          body="Add an idea and Spark will look for papers about it."
          action={<Button onClick={() => openCapture({ type: "thought" })}>Capture</Button>}
        />
      ) : (
        <>
          <ChipGroup label="Show" className="mb-4">
            <Chip selected={view === "new"} onClick={() => setView("new")}>
              New · {fresh.length}
            </Chip>
            <Chip selected={view === "kept"} onClick={() => setView("kept")}>
              Kept
            </Chip>
            <button
              type="button"
              aria-haspopup="dialog"
              onClick={() => setPicking(true)}
              className="type-body-s inline-flex min-h-tap max-w-[220px] items-center gap-1.5 rounded-full border border-line-strong px-4 text-ink"
            >
              <span className="truncate">{ideaName ?? "All ideas"}</span>
              <span aria-hidden="true" className="text-[0.625rem]">
                ▼
              </span>
            </button>
          </ChipGroup>

          {shown.length === 0 ? (
            <p className="type-body-s py-6 text-ink-muted">
              {view === "kept" ? "Papers you keep show up here." : "Nothing new tonight. Spark checks again tomorrow."}
            </p>
          ) : (
            <ul className="space-y-3.5" aria-label={view === "new" ? "New matches" : "Kept papers"}>
              {shown.map((m) => (
                <li key={m.edge.id}>
                  <MatchCard match={m} />
                </li>
              ))}
            </ul>
          )}
          {view === "new" && shown.length > 0 && (
            <p className="type-meta mt-8 text-center">
              That’s everything new. Spark checks arXiv and Semantic Scholar each night.
            </p>
          )}

          <Sheet open={picking} onClose={() => setPicking(false)} title="Show matches for">
            <ChipGroup label="Ideas">
              <Chip
                selected={ideaId === null}
                onClick={() => {
                  setIdeaId(null);
                  setPicking(false);
                }}
              >
                All ideas
              </Chip>
              {ideas.map(([id, title]) => (
                <Chip
                  key={id}
                  selected={ideaId === id}
                  onClick={() => {
                    setIdeaId(id);
                    setPicking(false);
                  }}
                >
                  {title}
                </Chip>
              ))}
            </ChipGroup>
          </Sheet>
        </>
      )}
    </>
  );
}

function MatchCard({ match }: { match: ResearchMatch }) {
  const online = useOnline();
  const [leaving, setLeaving] = useState(false);
  const { paper, idea, edge } = match;
  const kept = match.state === "kept";
  const url = paper.source_url ? String(paper.source_url) : null;

  // The card collapses out of New over 260 ms, then the change is saved (SCREENS §5.3).
  const leave = (act: () => Promise<void>) => {
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    setLeaving(true);
    setTimeout(() => void act(), still ? 0 : LEAVE_MS);
  };

  return (
    <article
      aria-label={`${kept ? "Kept paper" : "Match"}: ${String(paper.title)}`}
      className={`match-card rounded-l px-4 py-3.5 ${kept ? "bg-surface" : "border border-dashed border-accent bg-surface"} ${
        leaving ? "match-card-leaving" : ""
      }`}
    >
      <p className="type-caption flex items-center gap-1.5">
        <NodeShape type="source" size={14} />
        {paperSource(paper)}
      </p>
      {kept ? (
        <Link to="/note/$noteId" params={{ noteId: paper.id }} className="match-title mt-1 block break-words">
          {String(paper.title)}
        </Link>
      ) : (
        <h2 className="match-title mt-1 break-words">{String(paper.title)}</h2>
      )}
      {authorsLine(paper) && <p className="type-caption mt-1">{authorsLine(paper)}</p>}
      <div className="my-3 border-t border-line" />
      <p className="type-caption flex items-center gap-1.5 font-semibold text-accent">
        <CompanionMark size={18} />
        Matches your idea
      </p>
      <Link
        to="/note/$noteId"
        params={{ noteId: idea.id }}
        className="type-body-s mt-1 block break-words underline decoration-dotted underline-offset-4"
      >
        {String(idea.title)}
      </Link>
      {edge.reason ? <p className="type-companion mt-1.5 text-[1rem]">{String(edge.reason)}</p> : null}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {!kept && (
          <>
            <Button className="border-accent! text-accent!" onClick={() => leave(() => keepMatch(match))}>
              Keep
            </Button>
            <Button variant="ghost" className="text-ink-muted" onClick={() => leave(() => dismissMatch(match))}>
              Dismiss
            </Button>
          </>
        )}
        <span className="ml-auto flex items-center gap-2">
          {url && !online && <span className="type-caption">Needs a connection</span>}
          {url && online ? (
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="type-body-s inline-flex min-h-tap items-center px-1 underline underline-offset-4"
            >
              Open ↗
            </a>
          ) : url ? (
            <button type="button" disabled className="type-body-s inline-flex min-h-tap items-center px-1 text-ink-dim">
              Open ↗
            </button>
          ) : null}
        </span>
      </div>
    </article>
  );
}
