/**
 * The calendar (P3-14, D-109, D-110, D-114): Google's events and Spark's timed tasks together.
 * Laptop and tablet: the week, Monday to Sunday. Phone: one day, opening on today, with a
 * 7-day strip, a swipe either way, and the whole week a tap away. Composed from the owner's
 * answers, not designed; flagged in DESIGN_REVIEW.
 *
 * Everything is read from the device and every move is written to it, so it all works with the
 * laptop offline; Google hears of a move at the laptop's next sync.
 *
 * `?plan=` ("See it in your week" on a plan that hasn't started) adds the plan's proposed
 * times, dashed as the companion's suggestions are; nothing about them can be changed here.
 */

import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate, useSearch } from "@tanstack/react-router";
import { type TouchEvent, useRef, useState, useSyncExternalStore } from "react";

import { useConnection, useDevState } from "../../app/devState";
import { Button, IconButton } from "../../components/Button";
import { ScreenHeader } from "../../components/ScreenHeader";
import { Sheet } from "../../components/Sheet";
import { type Block, type Place, clockAt } from "../../lib/calendarGrid";
import { type DayKey, addDays, dayKey, startOfDay, startOfWeek } from "../../lib/dates";
import { fetchSettings } from "../../lib/settings";
import { showToast } from "../../lib/toast";
import { useNow } from "../../lib/useNow";
import { CaptureButton } from "../capture/CaptureButton";
import { openCapture } from "../capture/store";
import { TaskSheet } from "../today/TaskSheet";
import { type Scope, type TaskDraft, canEvery, changesOf, draftOf, everyLabel, saveTask } from "../today/taskEdit";
import { TimeGrid } from "./TimeGrid";
import { useCalendar } from "./data";

const WIDE = "(min-width: 37.5rem)"; // sm: from tablet up, the week
const wideQuery = () => window.matchMedia(WIDE);
const watchWide = (changed: () => void) => {
  const query = wideQuery();
  query.addEventListener("change", changed);
  return () => query.removeEventListener("change", changed);
};

const dayMonth = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const dayLong = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long" });
const dayShort = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" }); // beside Today and Week
const letter = new Intl.DateTimeFormat("en-GB", { weekday: "narrow" });

const weekOf = (day: DayKey): DayKey[] => Array.from({ length: 7 }, (_, n) => addDays(startOfWeek(day), n));

export function CalendarPage() {
  const now = useNow();
  const today = dayKey(now);
  const search = useSearch({ from: "/calendar" });
  const navigate = useNavigate({ from: "/calendar" });
  const empty = useDevState() === "empty";
  const wide = useSyncExternalStore(watchWide, () => wideQuery().matches);
  const day = search.day ?? today;
  const week = wide || search.view === "week";
  const shown = week ? weekOf(day) : [day];
  const view = useCalendar(shown, today, search.plan);
  const [editing, setEditing] = useState<Block | null>(null);
  const [asking, setAsking] = useState<{ block: Block; draft: TaskDraft } | null>(null);
  // Colours and the free window are the laptop's settings; the device keeps the last it had.
  const connection = useConnection();
  useQuery({
    queryKey: ["settings"],
    queryFn: fetchSettings,
    enabled: connection.laptopReachable === true && !connection.signedOut,
    retry: false,
  });
  const swipe = useRef<{ x: number; y: number } | null>(null);

  const go = (to: DayKey, toView: "day" | "week" = week && !wide ? "week" : "day") =>
    void navigate({
      search: { plan: search.plan, day: to === today ? undefined : to, view: toView === "week" ? ("week" as const) : undefined },
      replace: true,
    });
  const step = (n: number) => go(addDays(day, week ? 7 * n : n));

  const save = async (block: Block, draft: TaskDraft, scope: Scope) => {
    setAsking(null);
    const changes = changesOf(block.task!, draft, block.occurrence, scope);
    if (!changes || Object.keys(changes).length === 0) return;
    const undo = await saveTask(block.task!, changes);
    showToast(block.occurrence && scope === "one" ? "Moved this one" : "Moved", () => void undo());
  };
  const place = (block: Block, to: Place) => {
    const was = draftOf(block.task!, block.occurrence);
    // A task with no length of its own keeps none unless it was resized.
    const minutes = to.minutes === block.to - block.from ? was.minutes : to.minutes;
    const draft = { day: to.day, time: clockAt(to.from), minutes };
    if (block.occurrence && canEvery(block.task!, block.occurrence, draft)) setAsking({ block, draft });
    else void save(block, draft, "one");
  };

  const onTouchStart = (e: TouchEvent) => {
    const t = e.touches[0]!;
    swipe.current = e.touches.length === 1 ? { x: t.clientX, y: t.clientY } : null;
  };
  const onTouchEnd = (e: TouchEvent) => {
    const from = swipe.current;
    swipe.current = null;
    const t = e.changedTouches[0];
    if (!from || !t) return;
    const [dx, dy] = [t.clientX - from.x, t.clientY - from.y];
    if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) step(dx < 0 ? 1 : -1);
  };

  const preview = view?.preview ?? null;
  const days = view?.days.map((d) => (empty ? { ...d, allDay: [], blocks: [] } : d));
  const nothing = days?.every((d) => d.blocks.length === 0 && d.allDay.length === 0);
  const monday = startOfWeek(day);
  const span = `${dayMonth.format(startOfDay(monday))} – ${dayMonth.format(startOfDay(addDays(monday, 6)))}`;
  const atNow = week ? startOfWeek(today) === monday : day === today;

  return (
    <div className="flex h-[calc(100dvh-62px-var(--dock-extra,0px)-env(safe-area-inset-bottom))] flex-col px-3 sm:px-6 lg:h-dvh lg:px-8 lg:pb-4">
      <div className="px-2.5 sm:px-0">
        <ScreenHeader title="Calendar" compact actions={<CaptureButton className="lg:hidden" />} />
        {preview && (
          <div className="mb-2 flex flex-wrap items-center gap-x-4">
            <p className="type-body-s text-accent">Where “{String(preview.goal.title)}” would go. Nothing is set until you start it.</p>
            <Link
              to="/goals/$goalId"
              params={{ goalId: preview.goal.id }}
              className="type-body-s inline-flex min-h-tap items-center underline underline-offset-4"
            >
              Back to the plan
            </Link>
          </div>
        )}
        <div className="flex items-center gap-1 pb-1">
          <IconButton icon="chevron" label={week ? "Week before" : "Day before"} className="-ml-3 rotate-180" onClick={() => step(-1)} />
          <h2 className="type-body-s min-w-0 truncate" aria-live="polite">
            {week ? span : dayShort.format(startOfDay(day))}
          </h2>
          <IconButton icon="chevron" label={week ? "Week after" : "Day after"} onClick={() => step(1)} />
          <span className="flex-1" />
          {!atNow && (
            <Button variant="ghost" className="!type-body-s" onClick={() => go(today)}>
              Today
            </Button>
          )}
          {!wide && (
            <Button variant="ghost" className="-mr-3 !type-body-s" onClick={() => go(day, week ? "day" : "week")}>
              {week ? "Day" : "Week"}
            </Button>
          )}
        </div>
        {!week && <Strip day={day} today={today} onDay={(d) => go(d, "day")} />}
        {nothing && <p className="type-caption pb-1.5">Nothing at a set time {week ? "this week" : "on this day"}. Tap a time to add a task there.</p>}
      </div>

      {days && (
        <div className="flex min-h-0 flex-1 flex-col" onTouchStart={week ? undefined : onTouchStart} onTouchEnd={week ? undefined : onTouchEnd}>
          <TimeGrid
            key={`${week}-${search.plan ?? ""}`}
            days={days}
            now={now}
            today={today}
            narrow={week && !wide}
            heads={week}
            onOpen={setEditing}
            onPlace={place}
            onAdd={(d, time) => openCapture({ type: "task", slot: { day: d, time } })}
            onDay={wide ? undefined : (d) => go(d, "day")}
          />
        </div>
      )}

      {editing && (
        <TaskSheet task={editing.task!} occurrence={editing.occurrence} caption={editing.goal} onClose={() => setEditing(null)} />
      )}
      {asking && (
        <Sheet open onClose={() => setAsking(null)} title="Just this one?" caption={asking.block.title}>
          <p className="type-body-s text-ink-muted">
            {dayLong.format(startOfDay(asking.draft.day))} at {asking.draft.time}
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Button data-autofocus onClick={() => void save(asking.block, asking.draft, "one")}>
              This one
            </Button>
            <Button onClick={() => void save(asking.block, asking.draft, "every")}>{everyLabel(asking.block.task!.rrule!)}</Button>
          </div>
        </Sheet>
      )}
    </div>
  );
}

/** The phone's week in one row: tap a day to see it. */
function Strip({ day, today, onDay }: { day: DayKey; today: DayKey; onDay: (day: DayKey) => void }) {
  return (
    <div role="group" aria-label="Days" className="flex justify-between pb-2">
      {weekOf(day).map((d) => {
        const date = startOfDay(d);
        const on = d === day;
        return (
          <button
            key={d}
            type="button"
            aria-label={dayLong.format(date)}
            aria-pressed={on}
            aria-current={d === today ? "date" : undefined}
            onClick={() => onDay(d)}
            className={`flex size-tap flex-col items-center justify-center rounded-full ${on ? "bg-ink text-on-ink" : "text-ink"}`}
          >
            <span className={`type-tab ${on ? "" : "text-ink-muted"}`}>{letter.format(date)}</span>
            <span className={`type-body-s leading-tight tabular-nums ${d === today ? "font-semibold underline underline-offset-4" : ""}`}>{date.getDate()}</span>
          </button>
        );
      })}
    </div>
  );
}
