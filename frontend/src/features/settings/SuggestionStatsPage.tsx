/**
 * Suggestion quality (P2-11, ARCHITECTURE §8 "Quality signal", D-077): how the suggested
 * links are doing, kept or dismissed, by kind of pair, prompt version and model. An
 * internal page, opened from Settings. SCREENS has no design for it, so it's composed
 * from Panel and ListRow and flagged in DESIGN_REVIEW. Laptop-only.
 */

import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { useConnection, useDevState } from "../../app/devState";
import { List, ListRow } from "../../components/ListRow";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { laptopUnavailableReason } from "../../lib/connection";
import {
  countsLine,
  fetchSuggestionStats,
  groupStats,
  judgedLine,
  keepRateLine,
  pairLabel,
} from "../../lib/suggestionStats";

const CAPTION =
  "Suggested links you kept or dismissed, by kind of pair, prompt and model. A link untouched for 30 days has faded.";

function Note({ children }: { children: React.ReactNode }) {
  return <p className="type-body-s text-ink-muted">{children}</p>;
}

export function SuggestionStatsPage() {
  const connection = useConnection();
  const dev = useDevState();
  const offline = laptopUnavailableReason(connection);
  const reachable = !offline && connection.laptopReachable === true && !connection.signedOut;
  const stats = useQuery({
    queryKey: ["suggestion-stats"],
    queryFn: fetchSuggestionStats,
    enabled: reachable,
    retry: false,
  });
  const groups = dev === "empty" ? [] : groupStats(stats.data ?? []);

  let body;
  if (offline) {
    body = <Note>{offline}</Note>;
  } else if (connection.signedOut) {
    body = (
      <Note>
        <Link to="/login" className="underline underline-offset-4">
          Sign in to see it
        </Link>
      </Note>
    );
  } else if (stats.isError || dev === "error") {
    body = <Note>The laptop didn’t send the numbers. Try again in a moment.</Note>;
  } else if (!stats.data && dev !== "empty") {
    body = <Note>Checking…</Note>;
  } else if (groups.length === 0) {
    body = <Note>No suggested links yet. Spark suggests some once it has read a new note.</Note>;
  } else {
    body = groups.map((group) => (
      <section key={group.label} className="mt-4 first:mt-0" aria-label={group.label}>
        <Panel>
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 className="type-title break-words">{group.label}</h2>
            <span className="type-meta">{keepRateLine(group.total)}</span>
          </div>
          <p className="type-caption mt-1">
            {countsLine(group.total)} · {judgedLine(group.total)}
          </p>
          <div className="mt-2">
            <List label={`By kind of pair, ${group.label}`}>
              {group.rows.map((row) => (
                <ListRow
                  key={row.pair_type}
                  title={pairLabel(row.pair_type)}
                  meta={`${countsLine(row)} · ${judgedLine(row)}`}
                  trailing={keepRateLine(row)}
                />
              ))}
            </List>
          </div>
        </Panel>
      </section>
    ));
  }

  return (
    <>
      <ScreenHeader title="Suggestion quality" back={{ to: "/settings", label: "Settings" }} />
      <p className="type-caption -mt-2 mb-6 max-w-prose">{CAPTION}</p>
      {body}
    </>
  );
}
