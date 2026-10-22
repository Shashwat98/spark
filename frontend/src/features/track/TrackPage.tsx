import { EmptyState } from "../../components/EmptyState";
import { ScreenHeader } from "../../components/ScreenHeader";

/**
 * Track, first run (SCREENS.md §7.1). TODO(P1-14): the describe field, "Build it myself",
 * the builder and the Track overview.
 */
export function TrackPage() {
  return (
    <>
      <ScreenHeader title="Track" />
      <EmptyState
        illustration="sapling"
        title="Nothing growing here yet."
        body="Describe what you’d like to track and I’ll sketch a structure you can edit."
      />
    </>
  );
}
