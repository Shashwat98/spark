/**
 * Calm "Coming in a later phase" screens for Review (Goals had one until P3-06) (P1-10; Brain and Journal
 * had one until P2-15 and P2-17). Composed from the design system: these screens aren't
 * designed for Phase 1, and the copy is flagged for review (D-048).
 */

import { EmptyState } from "../../components/EmptyState";
import type { IllustrationName } from "../../components/Illustrations";
import { ScreenHeader } from "../../components/ScreenHeader";

export type LaterArea = "review";

const COPY: Record<LaterArea, { title: string; body: string; illustration: IllustrationName }> = {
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
      <ScreenHeader title={copy.title} />
      <EmptyState illustration={copy.illustration} title="Coming in a later phase." body={copy.body} />
    </>
  );
}

export const ReviewPage = () => <ComingLater area="review" />;
