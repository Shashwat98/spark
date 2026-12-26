/**
 * Settings (SCREENS.md §14, P1-13): sync status with the AI queue (P2-05, D-071),
 * appearance, levels per area, the display name (laptop only, D-030) and export (D-031).
 * The status panel links to the suggested links' keep/dismiss stats (P2-11, D-077); the
 * research radar's section runs it now and says when it last looked (P2-13, D-079).
 * "Always dark in Journal" (P2-17, D-083) sits in Appearance; the Journal section imports
 * journal files (P2-18, D-084). Goals holds the hours a week for all goals (P3-03, D-101), a
 * server setting like the name (composed, not designed; flagged in DESIGN_REVIEW). Calendar
 * connects Google Calendar from the laptop and picks the calendars to read (P3-10, D-108).
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useLiveQuery } from "dexie-react-hooks";
import { type FormEvent, type ReactNode, useEffect, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { TextField } from "../../components/Input";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { StatusDot } from "../../components/StatusPill";
import { Stepper } from "../../components/Stepper";
import { ColourPicker } from "../../components/ColourPicker";
import { Switch } from "../../components/Switch";
import { aiQueueLine } from "../../lib/aiStatus";
import {
  type CalendarStatus,
  calendarBlocker,
  calendarSyncLine,
  chooseAndSync,
  connectHref,
  disconnectCalendar,
  syncCalendar,
  fetchCalendars,
  onLaptop,
  returnedMessage,
  sendTasksAndSync,
} from "../../lib/calendar";
import type { Colour } from "../../lib/colours";
import { laptopUnavailableReason } from "../../lib/connection";
import { getDB } from "../../lib/db";
import {
  type ExportStatus,
  backupProblem,
  exportBlocker,
  fetchExportStatus,
  lastExportLine,
  runExport,
} from "../../lib/export";
import { Refused } from "../../lib/http";
import { update } from "../../lib/repo";
import { type RadarStatus, fetchRadarStatus, radarBlocker, radarLine, radarNote, runRadar } from "../../lib/radar";
import { dayKey, startOfWeek } from "../../lib/dates";
import { weekTotal } from "../../lib/goalStats";
import {
  type ServerSettings,
  type StretchDraft,
  type WindowDraft,
  draftOf,
  fetchSettings,
  saveCalendarColour,
  saveDisplayName,
  saveFreeWindow,
  saveGoalGap,
  saveGoalWeekMinutes,
  useCalendarColours,
  useDisplayName,
  useFreeWindow,
  useGoalGap,
  useGoalWeekMinutes,
  weekMinutesFrom,
  windowOf,
} from "../../lib/settings";
import { journalDark, setJournalDark } from "../../lib/journal";
import { loaderOnOpen, setLoaderOnOpen } from "../../lib/splash";
import { persistenceStatus } from "../../lib/storage";
import { getSyncEngine } from "../../lib/sync";
import { type ThemeChoice, getThemeChoice, setThemeChoice } from "../../lib/theme";
import { clockOrDate, timeAgo } from "../../lib/time";
import { showToast } from "../../lib/toast";
import { JournalImport } from "./JournalImport";

const THEMES: { value: ThemeChoice; label: string }[] = [
  { value: "system", label: "System" },
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
];

const STORAGE_WORDS = {
  persisted: "Kept safe on this device",
  "best-effort": "May be cleared if space runs low",
  unsupported: "Can’t be protected in this browser",
} as const;

function Section({ title, children, caption }: { title: string; children: ReactNode; caption?: ReactNode }) {
  return (
    <section className="mt-8" aria-labelledby={`settings-${title}`}>
      <h2 id={`settings-${title}`} className="type-heading mb-3">
        {title}
      </h2>
      {children}
      {caption && <p className="type-caption mt-3">{caption}</p>}
    </section>
  );
}

function Row({ term, children }: { term: string; children: ReactNode }) {
  return (
    <div className="flex min-h-11 items-baseline justify-between gap-4 border-b border-line py-2.5 last:border-b-0">
      <dt className="type-body-s shrink-0 whitespace-nowrap text-ink-muted">{term}</dt>
      <dd className="type-body-s text-right">{children}</dd>
    </div>
  );
}

function Dot({ filled }: { filled: boolean }) {
  return (
    <span
      aria-hidden="true"
      className={`mr-2 inline-block size-1.5 rounded-full border border-current align-middle ${filled ? "bg-ink" : ""}`}
    />
  );
}

function StatusPanel() {
  const connection = useConnection();
  const offline = laptopUnavailableReason(connection);
  const storage = useQuery({ queryKey: ["persistence"], queryFn: persistenceStatus });
  const [, tick] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => tick((n) => n + 1), 30_000); // keep "2 min ago" fresh
    return () => clearInterval(timer);
  }, []);

  const sync = connection.syncing
    ? `Syncing ${connection.pending > 0 ? `${connection.pending}` : ""}…`.replace(" …", "…")
    : connection.lastSyncedAt
      ? `Synced ${timeAgo(connection.lastSyncedAt)}`
      : "Not synced yet";
  const waiting = connection.pending === 0 ? "Nothing" : `${connection.pending} ${connection.pending === 1 ? "item" : "items"}`;
  const laptop =
    connection.signedOut ? (
      <Link to="/login" className="underline underline-offset-4">
        Reachable · sign in to sync
      </Link>
    ) : connection.laptopReachable ? (
      <>
        <Dot filled />
        Reachable
      </>
    ) : connection.laptopReachable === false && !connection.lastSyncedAt ? (
      <>
        <Dot filled={false} />
        Not set up yet
      </>
    ) : connection.laptopReachable === false ? (
      <>
        <Dot filled={false} />
        Offline{connection.offlineSince ? ` since ${clockOrDate(connection.offlineSince)}` : ""}
      </>
    ) : (
      "Checking…"
    );

  return (
    <Panel>
      <div className="flex items-center justify-between gap-3">
        <h2 className="type-title">Status</h2>
        <span className="flex items-center gap-3">
          {offline && <span className="type-caption">{offline}</span>}
          <Button disabled={Boolean(offline) || connection.syncing} onClick={() => void getSyncEngine().syncNow()}>
            Sync now
          </Button>
        </span>
      </div>
      <dl className="mt-2">
        <Row term="Sync">{sync}</Row>
        <Row term="Waiting to sync">{waiting}</Row>
        <Row term="Laptop">{laptop}</Row>
        <Row term="AI queue">
          <AiQueue />
        </Row>
        <Row term="This device">{storage.data ? STORAGE_WORDS[storage.data] : "…"}</Row>
        <Row term="Suggested links">
          <Link to="/settings/suggestions" className="underline underline-offset-4">
            Suggestion quality
          </Link>
        </Row>
      </dl>
    </Panel>
  );
}

function AiQueue() {
  const line = aiQueueLine(useConnection());
  return (
    <>
      {line.dot !== "none" && <StatusDot kind={line.dot} className="mr-2 align-middle" />}
      {line.text}
    </>
  );
}

function NameSection() {
  const connection = useConnection();
  const offline = laptopUnavailableReason(connection);
  const cached = useDisplayName();
  const [draft, setDraft] = useState<string | null>(null);
  const server = useQuery({
    queryKey: ["settings"],
    queryFn: fetchSettings,
    enabled: connection.laptopReachable === true && !connection.signedOut,
    retry: false,
  });
  const save = useMutation({
    mutationFn: saveDisplayName,
    onSuccess: () => {
      setDraft(null);
      showToast("Saved");
    },
  });
  const value = draft ?? server.data?.display_name ?? cached;
  const locked = Boolean(offline) || Boolean(connection.signedOut);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (draft !== null && draft.trim()) save.mutate(draft.trim());
  };

  return (
    <Section title="Your name" caption="Used in the greeting on Today.">
      <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
        <TextField
          label="Name in the greeting"
          value={value}
          maxLength={40}
          disabled={locked}
          onChange={(event) => setDraft(event.target.value)}
          className="min-w-0 flex-1 basis-56"
        />
        <Button type="submit" disabled={locked || draft === null || !draft.trim() || save.isPending}>
          Save
        </Button>
      </form>
      {locked && (
        <p className="type-caption mt-2">{connection.signedOut ? "Sign in to change it" : offline}</p>
      )}
      {save.isError && <p className="type-body-s mt-2">That didn’t save. Try again.</p>}
    </Section>
  );
}

/** Minutes as hours for the field: "6", "7.5". */
const hoursText = (minutes: number | null | undefined) => (minutes == null ? "" : String(Math.round(minutes / 6) / 10));

function GoalsSection() {
  const connection = useConnection();
  const offline = laptopUnavailableReason(connection);
  const cached = useGoalWeekMinutes();
  const [draft, setDraft] = useState<string | null>(null);
  const server = useQuery({
    queryKey: ["settings"],
    queryFn: fetchSettings,
    enabled: connection.laptopReachable === true && !connection.signedOut,
    retry: false,
  });
  const save = useMutation({
    mutationFn: saveGoalWeekMinutes,
    onSuccess: () => {
      setDraft(null);
      showToast("Saved");
    },
  });
  const value = draft ?? hoursText(server.data ? server.data.goal_week_minutes : cached);
  const minutes = draft === null ? null : weekMinutesFrom(draft);
  const locked = Boolean(offline) || Boolean(connection.signedOut);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (minutes !== null) save.mutate(minutes);
  };

  return (
    <Section title="Goals" caption="All your goals together. Each plan also fits the hours you gave its goal.">
      <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
        <TextField
          label="Hours a week for all goals"
          value={value}
          inputMode="decimal"
          placeholder="Not set yet"
          disabled={locked}
          onChange={(event) => setDraft(event.target.value)}
          className="min-w-0 flex-1 basis-56"
        />
        <Button type="submit" disabled={locked || minutes === null || save.isPending}>
          Save
        </Button>
      </form>
      {locked && (
        <p className="type-caption mt-2">{connection.signedOut ? "Sign in to change it" : offline}</p>
      )}
      {!locked && draft !== null && draft.trim() !== "" && minutes === null && (
        <p className="type-caption mt-2">Up to 168 hours, the whole week.</p>
      )}
      {save.isError && <p className="type-body-s mt-2">That didn’t save. Try again.</p>}
      <FreeWindowForm server={server.data} locked={locked} />
      <GapForm server={server.data} locked={locked} />
    </Section>
  );
}

/** One side of the free window: a switch, then From and To. */
function StretchFields({
  label,
  id,
  value,
  disabled,
  onChange,
}: {
  label: string;
  id: string;
  value: StretchDraft;
  disabled: boolean;
  onChange: (next: StretchDraft) => void;
}) {
  return (
    <div>
      <Switch label={label} checked={value.on} disabled={disabled} onChange={(on) => onChange({ ...value, on })} />
      {value.on && (
        <div className="flex gap-3 pb-3">
          <TextField
            id={`${id}-from`}
            label="From"
            type="time"
            value={value.start}
            disabled={disabled}
            onChange={(event) => onChange({ ...value, start: event.target.value })}
            className="min-w-0 flex-1"
          />
          <TextField
            id={`${id}-to`}
            label="To"
            type="time"
            value={value.end}
            disabled={disabled}
            onChange={(event) => onChange({ ...value, end: event.target.value })}
            className="min-w-0 flex-1"
          />
        </div>
      )}
    </div>
  );
}

/**
 * The free window (P3-11, D-098d; composed, flagged in DESIGN_REVIEW): when goals can have
 * time. Set, it replaces the typed hours: the week's total is the window minus calendar busy
 * time, counted on this device from what it last pulled.
 */
function FreeWindowForm({ server, locked }: { server: ServerSettings | undefined; locked: boolean }) {
  const queryClient = useQueryClient();
  const cached = useFreeWindow();
  const saved = server ? server.goal_free_window : cached;
  const [draft, setDraft] = useState<WindowDraft | null>(null);
  const shown = draft ?? draftOf(saved);
  const next = windowOf(shown);
  const save = useMutation({
    mutationFn: saveFreeWindow,
    onSuccess: (data) => {
      queryClient.setQueryData(["settings"], data); // or the old window shows until the next read
      setDraft(null);
      showToast(data.goal_free_window ? "Saved" : "Cleared");
    },
  });
  const monday = startOfWeek(dayKey());
  const thisWeek = useLiveQuery(() => (saved ? weekTotal(monday) : Promise.resolve(null)), [saved, monday]);
  const hours = (minutes: number) => `${Math.round(minutes / 6) / 10} h`;

  return (
    <div className="mt-6">
      <h3 className="type-meta">Free time for goals</h3>
      <p className="type-caption mt-1">
        When goals can have time. Once it’s set, it replaces the hours above: Spark counts this week’s free time, less
        your calendar’s events.
      </p>
      <div className="mt-2 divide-y divide-line">
        <StretchFields
          label="Weekdays"
          id="free-weekdays"
          value={shown.weekdays}
          disabled={locked || save.isPending}
          onChange={(weekdays) => setDraft({ ...shown, weekdays })}
        />
        <StretchFields
          label="Weekends"
          id="free-weekends"
          value={shown.weekends}
          disabled={locked || save.isPending}
          onChange={(weekends) => setDraft({ ...shown, weekends })}
        />
      </div>
      {next === "invalid" && <p className="type-caption mt-2">The end comes after the start.</p>}
      {saved && thisWeek != null && draft === null && (
        <p className="type-body-s mt-2">This week: about {hours(thisWeek)} free for goals.</p>
      )}
      {draft !== null && next !== "invalid" && (
        <div className="mt-3">
          <Button disabled={locked || save.isPending} onClick={() => save.mutate(next)}>
            {next ? "Save" : "Clear it"}
          </Button>
        </div>
      )}
      {save.isError && <p className="type-body-s mt-2">That didn’t save. Try again.</p>}
    </div>
  );
}

/**
 * The time left free around a goal's slot (P3-13, D-113; composed, flagged in DESIGN_REVIEW):
 * 15 minutes unless the person changes it.
 */
function GapForm({ server, locked }: { server: ServerSettings | undefined; locked: boolean }) {
  const queryClient = useQueryClient();
  const cached = useGoalGap();
  const saved = server?.goal_gap_minutes ?? cached;
  const [draft, setDraft] = useState<number | null>(null);
  const save = useMutation({
    mutationFn: saveGoalGap,
    onSuccess: (data) => {
      queryClient.setQueryData(["settings"], data);
      setDraft(null);
      showToast("Saved");
    },
  });

  return (
    <div className="mt-6">
      <h3 className="type-meta">Room around goal times</h3>
      <p className="type-caption mt-1">
        When Spark gives a plan times in your week, it leaves this much between them and what’s around them.
      </p>
      {locked ? (
        <p className="type-body mt-2">{saved} min</p>
      ) : (
        <div className="mt-3">
          <Stepper label="Room around goal times" value={draft ?? saved} onChange={setDraft} step={5} min={0} max={120} unit="min" />
        </div>
      )}
      {draft !== null && draft !== saved && !locked && (
        <div className="mt-3">
          <Button disabled={save.isPending} onClick={() => save.mutate(draft)}>
            Save
          </Button>
        </div>
      )}
      {save.isError && <p className="type-body-s mt-2">That didn’t save. Try again.</p>}
    </div>
  );
}

/**
 * Google Calendar (P3-10, D-108; composed, flagged in DESIGN_REVIEW). Connect only in the
 * laptop's browser (Google comes back to 127.0.0.1); every device sees the state, chooses the
 * calendars to read and can disconnect.
 */
function CalendarSection() {
  const connection = useConnection();
  const blocker = calendarBlocker(connection);
  const queryClient = useQueryClient();
  const status = useQuery({
    queryKey: ["calendar"],
    queryFn: fetchCalendars,
    enabled: !blocker,
    retry: false,
  });
  const set = (data: CalendarStatus) => queryClient.setQueryData<CalendarStatus>(["calendar"], data);
  // After the laptop reads Google, this device pulls the events at once.
  const read = (data: CalendarStatus) => {
    set(data);
    void getSyncEngine().syncNow();
  };
  const choose = useMutation({ mutationFn: chooseAndSync, onSuccess: read });
  const sending = useMutation({ mutationFn: sendTasksAndSync, onSuccess: read });
  const colours = useCalendarColours();
  const colour = useMutation({
    mutationFn: ({ id, chosen }: { id: string; chosen: Colour | null }) => saveCalendarColour(id, chosen),
    onSuccess: (data) => queryClient.setQueryData(["settings"], data),
  });
  const syncNow = useMutation({ mutationFn: syncCalendar, onSuccess: read });
  const disconnect = useMutation({
    mutationFn: disconnectCalendar,
    onSuccess: (data) => {
      set(data);
      showToast("Disconnected from Google Calendar");
    },
  });
  // Back from Google's page: say how it went once, then tidy the address.
  useEffect(() => {
    const url = new URL(window.location.href);
    const message = returnedMessage(url.searchParams.get("calendar"));
    if (!message) return;
    showToast(message);
    // after the router's own scroll restoration on arrival
    setTimeout(() => document.getElementById("settings-Calendar")?.scrollIntoView({ block: "start" }), 300);
    url.searchParams.delete("calendar");
    window.history.replaceState(window.history.state, "", url.pathname + url.search + url.hash);
  }, []);

  const laptop = onLaptop(window.location.hostname);
  const connect = (label: string) =>
    laptop ? (
      <Button
        variant={label === "Reconnect" ? "primary" : "secondary"}
        onClick={() => window.location.assign(connectHref(`${window.location.origin}/settings`))}
      >
        {label}
      </Button>
    ) : (
      <span className="type-caption">Connect from Spark in the laptop’s browser.</span>
    );
  const data = status.data;

  return (
    <Section
      title="Calendar"
      caption="Spark reads the calendars you choose, and puts timed tasks in its own calendar named Spark. Only a task’s title, time, length and repeat go to Google."
    >
      {blocker ? (
        <p className="type-caption">{blocker}</p>
      ) : !data ? (
        <p className="type-caption">{status.isError ? "The laptop didn’t answer. Try again in a moment." : "Checking…"}</p>
      ) : !data.configured ? (
        <p className="type-body-s">
          Add your Google client to the laptop’s <code>.env</code> first. <code>docs/SETUP_CALENDAR.md</code> shows how.
        </p>
      ) : data.state === "not_connected" ? (
        <div className="flex flex-wrap items-center gap-3">
          <p className="type-body-s min-w-0 flex-1 basis-56">Not connected to Google Calendar.</p>
          {connect("Connect Google Calendar")}
        </div>
      ) : (
        <>
          {data.state === "needs_reconnect" && (
            <div className="mb-4 flex flex-wrap items-center gap-3">
              <p className="type-body-s min-w-0 flex-1 basis-56">
                Google needs you to reconnect. Calendar sync waits until then.
              </p>
              {connect("Reconnect")}
            </div>
          )}
          <dl>
            <Row term="Account">{data.account ?? "Google"}</Row>
            <Row term="Calendar">{data.state === "needs_reconnect" ? "Waiting to reconnect" : calendarSyncLine(data)}</Row>
          </dl>
          <h3 className="type-meta mt-5">Calendars to read</h3>
          <div className="divide-y divide-line">
            {data.calendars
              .filter((c) => !c.is_spark)
              .map((c) => (
                <div key={c.id}>
                  <Switch
                    label={c.name}
                    checked={c.read}
                    disabled={choose.isPending}
                    onChange={(read) => choose.mutate({ [c.id]: read })}
                  />
                  {c.read && (
                    <div className="pb-2">
                      <ColourPicker
                        label={`Colour of ${c.name} on the calendar`}
                        value={colours[c.id] ?? null}
                        disabled={colour.isPending}
                        onChange={(chosen) => colour.mutate({ id: c.id, chosen })}
                      />
                    </div>
                  )}
                </div>
              ))}
          </div>
          {data.calendars.some((c) => c.is_spark) && (
            <div className="mt-5">
              <h3 className="type-meta">Your tasks in Google</h3>
              <Switch
                label="Send timed tasks to Google Calendar"
                description="They go in Spark’s own calendar, “Spark”. Switching this off takes out the ones still to come."
                checked={data.send_tasks}
                disabled={sending.isPending}
                onChange={(on) => sending.mutate(on)}
              />
            </div>
          )}
          <div className="mt-4 flex flex-wrap gap-x-2">
            {data.state === "connected" && (
              <Button variant="ghost" className="-ml-3" disabled={syncNow.isPending} onClick={() => syncNow.mutate()}>
                {syncNow.isPending ? "Syncing…" : "Sync calendar now"}
              </Button>
            )}
            <Button
              variant="ghost"
              className={data.state === "connected" ? "" : "-ml-3"}
              disabled={disconnect.isPending}
              onClick={() => disconnect.mutate()}
            >
              Disconnect
            </Button>
          </div>
          {(choose.isError || sending.isError || disconnect.isError || syncNow.isError) && <p className="type-body-s mt-2">That didn’t save. Try again.</p>}
        </>
      )}
    </Section>
  );
}

function AppearanceSection() {
  const [choice, setChoice] = useState<ThemeChoice>(getThemeChoice);
  const [sisyphus, setSisyphus] = useState(loaderOnOpen);
  const [dark, setDark] = useState(journalDark);
  return (
    <Section title="Appearance" caption="Motion follows your system’s reduced-motion setting.">
      <ChipGroup label="Theme" equal className="max-w-[420px]">
        {THEMES.map((theme) => (
          <Chip
            key={theme.value}
            selected={choice === theme.value}
            onClick={() => {
              setChoice(theme.value);
              setThemeChoice(theme.value);
            }}
          >
            {theme.label}
          </Chip>
        ))}
      </ChipGroup>
      <div className="mt-4 max-w-[420px]">
        <Switch
          label="Always dark in Journal"
          description="The journal stays dark for writing at night, whatever the theme."
          checked={dark}
          onChange={(on) => {
            setDark(on);
            setJournalDark(on);
          }}
        />
      </div>
      <div className="mt-4 max-w-[420px]">
        <Switch
          label="Sisyphus when Spark opens"
          description="A quote and a few steps, about 8 seconds. Tap to skip."
          checked={sisyphus}
          onChange={(on) => {
            setSisyphus(on);
            setLoaderOnOpen(on);
          }}
        />
      </div>
    </Section>
  );
}

function LevelsSection() {
  const areas = useLiveQuery(async () => {
    const rows = await getDB().areas.filter((area) => !area.deleted_at && !area.archived_at).toArray();
    return rows.sort((a, b) => Number(a.sort_order ?? 9e9) - Number(b.sort_order ?? 9e9));
  });
  return (
    <Section
      title="Levels and XP"
      caption="Levels show as one quiet line. Turning them off hides them everywhere for that area."
    >
      {areas === undefined ? null : areas.length === 0 ? (
        <p className="type-body-s text-ink-muted">Areas you add on Track show up here.</p>
      ) : (
        <div className="divide-y divide-line">
          {areas.map((area) => (
            <Switch
              key={area.id}
              label={String(area.name)}
              checked={area.gamified !== false}
              onChange={(gamified) => void update("areas", area.id, { gamified })}
            />
          ))}
        </div>
      )}
    </Section>
  );
}

function RadarSection() {
  const connection = useConnection();
  const reachable = connection.laptopReachable === true && !connection.signedOut;
  const status = useQuery({
    queryKey: ["radar"],
    queryFn: fetchRadarStatus,
    enabled: reachable,
    retry: false,
    refetchInterval: (query) => (query.state.data?.running ? 5_000 : false),
  });
  const queryClient = useQueryClient();
  const run = useMutation({
    mutationFn: runRadar,
    onSuccess: (result) => queryClient.setQueryData<RadarStatus>(["radar"], result),
  });
  const blocker = radarBlocker(connection, status.data);
  const busy = run.isPending || Boolean(status.data?.running);
  const note = status.data ? radarNote(status.data) : null;

  return (
    <Section
      title="Research radar"
      caption="Each night Spark looks on arXiv and Semantic Scholar for new papers about your ideas."
    >
      <span className="flex flex-wrap items-center gap-3">
        <Button disabled={Boolean(blocker) || busy} onClick={() => run.mutate()}>
          {busy ? "Checking…" : "Check for papers now"}
        </Button>
        {blocker && <span className="type-caption">{blocker}</span>}
      </span>
      {status.data && !blocker && <p className="type-caption mt-3">{radarLine(status.data)}</p>}
      {note && !blocker && <p className="type-caption mt-1">{note}</p>}
      {run.isError && <p className="type-body-s mt-2">The laptop didn’t start it. Try again in a moment.</p>}
    </Section>
  );
}

function DataSection() {
  const connection = useConnection();
  const reachable = connection.laptopReachable === true && !connection.signedOut;
  const status = useQuery({ queryKey: ["export"], queryFn: fetchExportStatus, enabled: reachable, retry: false });
  const queryClient = useQueryClient();
  const run = useMutation({
    mutationFn: runExport,
    onSuccess: (result) => {
      queryClient.setQueryData<ExportStatus>(["export"], { folder: result.folder, last: result });
      showToast(result.dump_error ? "Exported, without the database backup" : "Exported");
    },
  });
  const blocker = exportBlocker(connection, status.data);
  const last = status.data?.last;
  const problem = run.isError
    ? run.error instanceof Refused
      ? run.error.message
      : "The export didn’t finish. Try again."
    : last
      ? backupProblem(last)
      : null;

  return (
    <Section
      title="Your data"
      caption="Markdown, CSV and JSON with a database backup, written on the laptop every night and when you ask."
    >
      <span className="flex flex-wrap items-center gap-3">
        <Button disabled={Boolean(blocker) || run.isPending} onClick={() => run.mutate()}>
          {run.isPending ? "Exporting…" : "Export everything"}
        </Button>
        {blocker && <span className="type-caption">{blocker}</span>}
      </span>
      {last && !blocker && <p className="type-caption mt-3 break-words">{lastExportLine(last)}</p>}
      {problem && !blocker && (
        <p role="status" className="type-body-s mt-2 break-words text-attention">
          {problem}
        </p>
      )}
    </Section>
  );
}

export function SettingsPage() {
  return (
    <>
      <ScreenHeader title="Settings" back={{ to: "/more", label: "More" }} />
      <StatusPanel />
      <NameSection />
      <GoalsSection />
      <CalendarSection />
      <AppearanceSection />
      <LevelsSection />
      <RadarSection />
      <Section title="Journal">
        <JournalImport />
      </Section>
      <DataSection />
    </>
  );
}
