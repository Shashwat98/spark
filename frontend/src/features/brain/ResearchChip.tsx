/**
 * The way into research matches (P2-16, SCREENS §5.1): "Research · 3 new" in the Brain
 * header on phones and the toolbar on desktop. Dashed accent while something new waits
 * (a companion proposal), plain otherwise. No push notifications (D-066).
 */

import { Link } from "@tanstack/react-router";

import { useDevState } from "../../app/devState";
import { chipText, newCount } from "../../lib/research";
import { useResearchMatches } from "../research/useResearch";

export function ResearchChip() {
  const dev = useDevState();
  const data = useResearchMatches();
  const count = dev === "empty" ? 0 : newCount(data?.matches ?? []);
  return (
    <Link
      to="/brain/research"
      className={`type-body-s inline-flex min-h-tap shrink-0 items-center whitespace-nowrap rounded-full border px-3.5 ${
        count > 0 ? "border-dashed border-accent text-accent" : "border-line-strong text-ink"
      }`}
    >
      {chipText(count)}
    </Link>
  );
}
