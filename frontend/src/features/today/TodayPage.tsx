import { Link } from "@tanstack/react-router";

import { EmptyState } from "../../components/EmptyState";
import { ScreenHeader } from "../../components/ScreenHeader";

const dateFormat = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long" });

/**
 * Today, first run (SCREENS.md §2.6): with no trackers yet, the log section is the
 * empty state. TODO(P1-15): the full Today (greeting, day dial, path, trackers, dock).
 */
export function TodayPage() {
  return (
    <>
      <ScreenHeader title="Today" meta={dateFormat.format(new Date())} />
      <EmptyState
        illustration="sapling"
        title="Nothing growing here yet."
        body="Describe what you’d like to track and I’ll sketch a structure you can edit."
        action={
          <Link
            to="/track"
            className="inline-flex min-h-tap items-center rounded-full border border-line-strong px-5 type-body"
          >
            Describe it
          </Link>
        }
      />
    </>
  );
}
