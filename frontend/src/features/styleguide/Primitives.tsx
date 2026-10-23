/**
 * Every primitive and connection state, for the styleguide and the screenshot pass.
 * `?sheet=open` and `?toast=show` open those on load so they can be captured.
 */

import { useEffect, useState } from "react";

import { AIAction, Button, IconButton } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { EmptyState } from "../../components/EmptyState";
import { CompanionMark, Icon, type IconName } from "../../components/icons";
import { TextArea, TextField } from "../../components/Input";
import { List, ListRow } from "../../components/ListRow";
import { Moon, MoonScale } from "../../components/MoonScale";
import { Panel } from "../../components/Panel";
import { Sheet } from "../../components/Sheet";
import { StatusPill } from "../../components/StatusPill";
import { Stepper } from "../../components/Stepper";
import type { ConnectionState } from "../../lib/connection";
import { showToast } from "../../lib/toast";

const BASE: ConnectionState = { laptopReachable: true, pending: 0, syncing: false, aiJobs: 0, problem: null };

const PILLS: [string, ConnectionState][] = [
  ["Synced", BASE],
  ["Syncing", { ...BASE, syncing: true, pending: 3 }],
  ["Laptop offline, 3 waiting", { ...BASE, laptopReachable: false, pending: 3 }],
  ["Laptop offline, nothing waiting", { ...BASE, laptopReachable: false }],
  ["AI working", { ...BASE, aiJobs: 2 }],
  ["AI paused (Ollama off)", { ...BASE, aiPaused: 4, aiAvailable: false, aiOff: "ollama" }],
  ["Problem (error)", { ...BASE, problem: "Sync paused · 2 changes need a look" }],
  ["First check", { ...BASE, laptopReachable: null }],
];

const ICONS: IconName[] = ["today", "track", "brain", "journal", "more", "plus", "minus", "check", "close", "chevron"];

function Demo({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mt-8 first:mt-0" data-primitive={title}>
      <h3 className="type-title mb-3">{title}</h3>
      {children}
    </div>
  );
}

export function Primitives() {
  const params = new URLSearchParams(location.search);
  const [sheetOpen, setSheetOpen] = useState(params.get("sheet") === "open");
  const [amount, setAmount] = useState("30");
  const [lunch, setLunch] = useState<string | null>("Home-cooked");
  const [hours, setHours] = useState<number | null>(7.5);
  const [quality, setQuality] = useState<number | null>(3);

  useEffect(() => {
    if (params.get("toast") === "show") showToast("Saved on this phone · 4 waiting to sync", () => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only on first render
  }, []);

  return (
    <div>
      <Demo title="Status pill">
        <ul className="space-y-3">
          {PILLS.map(([name, state]) => (
            <li key={name} className="grid gap-1 sm:grid-cols-[200px_1fr]">
              <span className="type-caption">{name}</span>
              <StatusPill state={state} />
            </li>
          ))}
        </ul>
      </Demo>

      <Demo title="Buttons">
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary">Save</Button>
          <Button>Export everything</Button>
          <Button variant="ghost">Start over</Button>
          <Button disabled>Sync now</Button>
          <IconButton icon="plus" label="Capture" variant="primary" size={50} />
          <IconButton icon="plus" label="Add" variant="secondary" />
        </div>
        <div className="mt-4 flex flex-col items-start gap-3">
          <AIAction>Sketch it</AIAction>
          <AIAction unavailable="Needs the laptop">Sketch it</AIAction>
          <AIAction unavailable="AI is off on the laptop">Sketch it</AIAction>
        </div>
      </Demo>

      <Demo title="Chips">
        <ChipGroup label="Lunch" equal>
          {["Home-cooked", "Outside", "Skipped"].map((choice) => (
            <Chip key={choice} selected={lunch === choice} onClick={() => setLunch(lunch === choice ? null : choice)}>
              {choice}
            </Chip>
          ))}
        </ChipGroup>
        <ChipGroup label="Guitar practice" equal className="mt-3">
          {["15 min", "30", "45", "Other"].map((option) => (
            <Chip key={option} selected={amount === option} onClick={() => setAmount(option)}>
              {option}
            </Chip>
          ))}
        </ChipGroup>
        <ChipGroup label="Link it to these?" className="mt-3">
          <Chip suggested>+ Solar wind</Chip>
          <Chip suggested>+ Magnetic sails</Chip>
          <Chip disabled>Not today</Chip>
        </ChipGroup>
      </Demo>

      <Demo title="Inputs">
        <TextField label="Quick log" hideLabel placeholder="What happened?" />
        <TextArea label="What would you like to keep an eye on?" className="mt-4" placeholder="Guitar practice and how I feel after…" />
      </Demo>

      <Demo title="Stepper">
        <Stepper label="Sleep" value={hours} onChange={setHours} step={0.5} unit="h" />
      </Demo>

      <Demo title="Moon-phase scale">
        <div className="max-w-[300px]">
          <MoonScale
            label="Sleep quality"
            value={quality}
            onChange={setQuality}
            labels={{ "1": "drained", "5": "great" }}
          />
        </div>
        <div className="mt-4 flex gap-4 text-ink" aria-hidden="true">
          {([1, 2, 3, 4, 5] as const).map((phase) => (
            <Moon key={phase} phase={phase} />
          ))}
        </div>
      </Demo>

      <Demo title="Panels">
        <div className="space-y-2">
          <Panel className="flex items-start gap-3">
            <CompanionMark />
            <p className="type-companion">Welcome back. No catching up needed: let’s just log today.</p>
          </Panel>
          <Panel>
            <div className="flex items-baseline justify-between gap-3">
              <h4 className="type-title">Guitar practice</h4>
              <span className="type-caption">3 days this week · best run 12 · Level 4</span>
            </div>
          </Panel>
        </div>
      </Demo>

      <Demo title="List rows">
        <List label="Example rows">
          <ListRow title="Health" meta="Sleep · Check-in" trailing="2 trackers" />
          <ListRow title="Music" meta="Guitar practice" trailing="1 tracker" />
          <ListRow title="Settings" meta="Sync, appearance, your data" to="/settings" />
        </List>
      </Demo>

      <Demo title="Sheet">
        <Button onClick={() => setSheetOpen(true)}>Open a sheet</Button>
        <Sheet
          open={sheetOpen}
          onClose={() => setSheetOpen(false)}
          title="Capture"
          footer={
            <>
              <span className="type-caption flex-1">Saved on this phone first</span>
              <Button variant="primary">Save</Button>
            </>
          }
        >
          <ChipGroup label="Capture type">
            {["Thought", "Link", "PDF", "Quick log", "Task"].map((type) => (
              <Chip key={type} selected={type === "Thought"}>
                {type}
              </Chip>
            ))}
          </ChipGroup>
          <TextArea label="Thought" hideLabel className="mt-4" placeholder="Could a magnetic sail use the solar wind…" data-autofocus />
        </Sheet>
      </Demo>

      <Demo title="Toast">
        <Button onClick={() => showToast("Done", () => {})}>Show a toast</Button>
        <p className="type-caption mt-2">Stays 5 s with Undo.</p>
      </Demo>

      <Demo title="Empty state">
        <EmptyState
          illustration="pebble-and-sapling"
          title="Your brain is quiet for now."
          body="Capture a thought or share a paper and it’ll start to connect."
          action={<Button>Capture</Button>}
        />
      </Demo>

      <Demo title="Icons">
        <ul className="flex flex-wrap gap-5 text-ink">
          {ICONS.map((name) => (
            <li key={name} className="flex flex-col items-center gap-1">
              <Icon name={name} />
              <span className="type-caption">{name}</span>
            </li>
          ))}
          <li className="flex flex-col items-center gap-1">
            <CompanionMark size={24} />
            <span className="type-caption">companion</span>
          </li>
        </ul>
      </Demo>
    </div>
  );
}
