/**
 * Today (SCREENS.md §2, P1-15): log today in seconds, see one gentle note, nothing else
 * competing. Header (day dial, date, greeting, status pill), the companion's note, today's
 * path, the tracker panels, and the dock's quick-log field. Everything is read from and
 * written to the device, so the whole screen works with the laptop offline.
 *
 * Phones: one column, the dock fixed above the tab bar. Tablet and up: two columns, the
 * header, note and path on the left and the trackers on the right (DESIGN.md §8). Desktop:
 * the quick-log field sits at the top of the main column instead of in a dock.
 */

import { Link, useSearch } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import { useDockHeight, useDockSlot } from "../../app/dock";
import { useDevState } from "../../app/devState";
import { EmptyState } from "../../components/EmptyState";
import { CompanionMark } from "../../components/icons";
import { Panel } from "../../components/Panel";
import { StatusPill } from "../../components/StatusPill";
import { addDays, dayKey, startOfDay } from "../../lib/dates";
import { useDisplayName } from "../../lib/settings";
import { greetingFor, useCompanionNote } from "./companion";
import { type PathItem, type TodayView, useToday } from "./data";
import { DayDial } from "./DayDial";
import { ProposedLogs } from "./ProposedLogs";
import { QuickLog } from "./QuickLog";
import { TaskPath } from "./TaskPath";
import { hasPath } from "./helpers";
import { useGoalsWeek } from "./goalsWeek";
import { TrackerPanel } from "./TrackerPanel";

const longDate = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long" });

/** The dock row: a 50 px field with 8 px above and below. */
const DOCK_ROW_PX = 66;

/** The clock, ticking each half minute, so the dial and the day roll over on their own. */
function useNow(): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 30_000);
    return () => window.clearInterval(timer);
  }, []);
  return now;
}

const EMPTY = (day: string): TodayView => ({
  day,
  hasTrackers: false,
  panels: [],
  more: [],
  path: [],
  stillOpen: [],
  upcoming: null,
  calendar: { allDay: [], timed: [] },
});

function CompanionNote({ text, goals = [] }: { text: string | undefined; goals?: { id: string; title: string }[] }) {
  const link = "type-companion underline decoration-accent/40 underline-offset-4";
  return (
    <Panel className="flex items-start gap-3">
      <span className="mt-0.5 shrink-0">
        <CompanionMark />
      </span>
      <div className="min-w-0 flex-1">
        <p className="type-companion min-h-[1.32em]">{text}</p>
        {/* Sundays (P3-09, D-093): a link to each running goal's Weekly adjust, never a badge. */}
        {goals.length === 1 && (
          <p className="mt-2">
            <Link to="/goals/$goalId/adjust" params={{ goalId: goals[0]!.id }} className={link}>
              Your goals’ week is ready to look at
            </Link>
          </p>
        )}
        {goals.length > 1 && (
          <>
            <p className="type-companion mt-2">Your goals’ week is ready to look at:</p>
            <ul className="mt-1 flex flex-col">
              {goals.map((g) => (
                <li key={g.id}>
                  <Link to="/goals/$goalId/adjust" params={{ goalId: g.id }} className={`${link} inline-flex min-h-tap items-center`}>
                    {g.title}
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </Panel>
  );
}

function LogSection({ view, yesterday }: { view: TodayView; yesterday: boolean }) {
  const [showMore, setShowMore] = useState(false);
  if (!view.hasTrackers) {
    return (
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
    );
  }
  return (
    <section aria-label={yesterday ? "Log for yesterday" : "Log"}>
      <div className="space-y-1.5">
        {view.panels.map((tracker) => (
          <TrackerPanel key={`${view.day}-${tracker.id}`} tracker={tracker} day={view.day} />
        ))}
      </div>
      {view.more.length > 0 && (
        <>
          <button
            type="button"
            aria-expanded={showMore}
            onClick={() => setShowMore(!showMore)}
            className="type-meta mt-2 min-h-tap underline underline-offset-4"
          >
            Log more · {view.more.length}
          </button>
          {showMore && (
            <div className="mt-1 space-y-1.5">
              {view.more.map((tracker) => (
                <TrackerPanel key={`${view.day}-${tracker.id}`} tracker={tracker} day={view.day} />
              ))}
            </div>
          )}
        </>
      )}
      <p className="mt-4">
        {yesterday ? (
          <Link to="/" search={{}} className="type-meta inline-flex min-h-tap items-center underline underline-offset-4">
            Back to today
          </Link>
        ) : (
          <Link
            to="/"
            search={{ day: "yesterday" }}
            className="type-meta inline-flex min-h-tap items-center underline underline-offset-4"
          >
            Log for yesterday
          </Link>
        )}
      </p>
    </section>
  );
}

export function TodayPage() {
  const now = useNow();
  const today = dayKey(now);
  const yesterday = useSearch({ from: "/" }).day === "yesterday";
  const day = yesterday ? addDays(today, -1) : today;
  const forceEmpty = useDevState() === "empty";

  // Earlier tasks completed during this visit stay where they were (§2.3).
  const [kept, setKept] = useState<ReadonlySet<string>>(() => new Set());
  const onCompleted = (item: PathItem) => {
    if (item.task.due_date && item.task.due_date < day) setKept(new Set([...kept, item.task.id]));
  };

  const live = useToday(day, { today, keepInPlace: kept });
  const view = forceEmpty ? EMPTY(day) : live;
  const name = useDisplayName();
  const note = useCompanionNote(today);
  const goalsWeek = useGoalsWeek(today);
  const dock = useDockSlot();
  useDockHeight(DOCK_ROW_PX);

  return (
    <>
      {dock &&
        createPortal(
          <div className="px-gutter py-2 sm:px-10 lg:hidden">
            <QuickLog id="quick-log" />
          </div>,
          dock,
        )}
      <div className="hidden pt-10 lg:block">
        <QuickLog id="quick-log-desktop" />
      </div>

      <div className="sm:grid sm:grid-cols-2 sm:gap-x-8 lg:gap-x-12">
        <div>
          <header className="flex items-start gap-4 pt-[22px] lg:pt-8">
            <DayDial now={now} />
            <div className="min-w-0 flex-1 pt-1">
              <p className="type-meta">{longDate.format(now)}</p>
              <h1 className="type-display mt-1">
                {greetingFor(now.getHours())}, {name}
              </h1>
              <StatusPill className="mt-3" />
            </div>
          </header>

          <div className="mt-6">
            <CompanionNote text={note} goals={forceEmpty ? [] : goalsWeek} />
          </div>

          {!forceEmpty && <ProposedLogs />}

          {yesterday && (
            <p className="type-meta mt-6" role="status">
              Logging for yesterday, {longDate.format(startOfDay(day))}
            </p>
          )}

          {view && hasPath(view) && (
            <div className="mt-6">
              <TaskPath key={day} view={view} today={today} onCompleted={onCompleted} />
            </div>
          )}
        </div>

        <div className="mt-6 sm:mt-[22px] lg:mt-8">{view && <LogSection view={view} yesterday={yesterday} />}</div>
      </div>
    </>
  );
}
