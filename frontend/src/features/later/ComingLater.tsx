/**
 * Calm "Coming in a later phase" screens for Brain, Journal, Goals and Review (P1-10).
 * Composed from the design system: these screens aren't designed for Phase 1, and the
 * copy is flagged for review (D-048).
 */

import { EmptyState } from "../../components/EmptyState";
import type { IllustrationName } from "../../components/Illustrations";
import { ScreenHeader } from "../../components/ScreenHeader";
import { AskNotes } from "../brain/AskNotes";
import { RecentNotes } from "../brain/RecentNotes";
import { CaptureButton } from "../capture/CaptureButton";

export type LaterArea = "brain" | "journal" | "goals" | "review";

const COPY: Record<LaterArea, { title: string; body: string; illustration: IllustrationName }> = {
  brain: {
    title: "Brain",
    body: "Your ideas, the papers they connect to, and the links between them will grow here.",
    illustration: "pebble-and-sapling",
  },
  journal: {
    title: "Journal",
    body: "A calm place to think out loud, with questions from Spark when you want them.",
    illustration: "tuft-and-moon",
  },
  goals: {
    title: "Goals",
    body: "Turn a goal into a week that fits, then adjust it kindly as you go.",
    illustration: "sapling",
  },
  review: {
    title: "Review",
    body: "A gentle look back at each week and month, with the data one tap away.",
    illustration: "tuft-and-moon",
  },
};

export function ComingLater({ area }: { area: LaterArea }) {
  const copy = COPY[area];
  return (
    <>
      {/* SCREENS §3.1: Brain and Journal headers carry the capture "+" (desktop has the rail's). */}
      <ScreenHeader
        title={copy.title}
        actions={area === "brain" || area === "journal" ? <CaptureButton className="lg:hidden" /> : undefined}
      />
      {/* Chat with notes lives on Brain until the graph arrives (P2-10, D-076). */}
      {area === "brain" && <AskNotes />}
      {/* Notes open from here until the graph does (P2-14). */}
      {area === "brain" && <RecentNotes />}
      <EmptyState illustration={copy.illustration} title="Coming in a later phase." body={copy.body} />
    </>
  );
}

export const BrainPage = () => <ComingLater area="brain" />;
export const JournalPage = () => <ComingLater area="journal" />;
export const GoalsPage = () => <ComingLater area="goals" />;
export const ReviewPage = () => <ComingLater area="review" />;
