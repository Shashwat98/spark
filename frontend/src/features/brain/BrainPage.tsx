/**
 * The Brain tab: the graph (P2-15, SCREENS §4; D-065, D-066, D-081).
 *
 * - Opens "Around this" on the last selected node, else the newest idea: radial and
 *   deterministic, ≤ 12 labelled 1-hop nodes and a "+n more" cluster, ≤ 16 faint 2-hop
 *   nodes, suggestions at 12 o'clock. "Everything" shows the whole brain in topic clusters.
 * - Everything is read from the device (lib/graph.ts, the twin of the laptop's ranking), so
 *   the graph renders offline and keep / dismiss work offline (queued, with Undo).
 * - Phones: the selected node in a bottom sheet with three snaps. Desktop: a right panel,
 *   the inline search, a legend, and a floating card at a hovered suggested line.
 */

import { useNavigate, useSearch } from "@tanstack/react-router";
import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { useDevState } from "../../app/devState";
import { Button, IconButton } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { StatusPill } from "../../components/StatusPill";
import { MOBILE } from "../../lib/graphLayout";
import { suggestionsFor } from "../../lib/notes";
import { CaptureButton } from "../capture/CaptureButton";
import { openCapture } from "../capture/store";
import { dismissWithUndo, keepWithUndo } from "../note/actions";
import { SuggestionCard } from "../note/SuggestionCard";
import { SearchField, SearchScreen } from "./BrainSearch";
import { GraphSheet } from "./GraphSheet";
import { type Snap, snapHeight } from "./logic";
import { Legend } from "./Legend";
import { NodePanel } from "./NodePanel";
import { usePalette } from "./graph/palette";
import { ResearchChip } from "./ResearchChip";
import { FilterChips, ScopeSwitch } from "./Toolbar";
import { type Filters, graphFilters, lastSelected, loadFilters, rememberSelected, saveFilters } from "./state";
import { brainNodes, useAround, useBrainRows, useEverything } from "./useBrain";

const GraphCanvas = lazy(() => import("./graph/GraphCanvas"));

function useMedia(query: string): boolean {
  const subscribe = useCallback(
    (notify: () => void) => {
      const list = window.matchMedia?.(query);
      list?.addEventListener?.("change", notify);
      return () => list?.removeEventListener?.("change", notify);
    },
    [query],
  );
  return useSyncExternalStore(subscribe, () => window.matchMedia?.(query).matches ?? false);
}

/** The height of the window above the tab bar, for the sheet's snaps. */
function useRoom(): number {
  const [room, setRoom] = useState(() => window.innerHeight - 62);
  useEffect(() => {
    const update = () => setRoom(window.innerHeight - 62);
    window.addEventListener("resize", update);
    return () => window.removeEventListener("resize", update);
  }, []);
  return room;
}

function useHeight(): [React.RefCallback<HTMLElement>, number] {
  const [height, setHeight] = useState(0);
  const observer = useRef<ResizeObserver | null>(null);
  const ref = useCallback((el: HTMLElement | null) => {
    observer.current?.disconnect();
    if (!el) return;
    observer.current = new ResizeObserver(([entry]) => setHeight(entry?.contentRect.height ?? 0));
    observer.current.observe(el);
  }, []);
  return [ref, height];
}

export function BrainPage() {
  const search = useSearch({ from: "/brain" });
  const navigate = useNavigate({ from: "/brain" });
  const dev = useDevState();
  const desktop = useMedia("(min-width: 64rem)");
  const reduced = useMedia("(prefers-reduced-motion: reduce)");
  const rows = useBrainRows();
  const palette = usePalette();
  const room = useRoom();
  const [stageRef, stageHeight] = useHeight();
  const toolbar = useRef<HTMLDivElement>(null);

  const [filters, setFilters] = useState<Filters>(loadFilters);
  const graphOptions = useMemo(() => graphFilters(filters), [filters]);
  const [expanded, setExpanded] = useState(false);
  const [snap, setSnap] = useState<Snap>("default");
  const [focusEdge, setFocusEdge] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);

  const everything = search.view === "everything";
  const around = useAround(rows, search.node ?? lastSelected(), graphOptions, desktop, expanded);
  const overview = useEverything(rows, graphOptions, everything, desktop);
  const scene = everything ? overview : around.scene;
  const selectedId = around.centerId;
  const searchable = useMemo(() => brainNodes(rows?.nodes ?? []), [rows]);

  const changeFilters = (next: Filters) => {
    setFilters(next);
    saveFilters(next);
  };

  const select = useCallback(
    (id: string) => {
      rememberSelected(id);
      setExpanded(false);
      setFocusEdge(null);
      setSearching(false);
      void navigate({ search: { node: id } });
    },
    [navigate],
  );
  const open = useCallback((id: string) => void navigate({ to: "/note/$noteId", params: { noteId: id } }), [navigate]);
  const scope = (all: boolean) => void navigate({ search: all ? { node: selectedId ?? undefined, view: "everything" } : { node: selectedId ?? undefined } });

  if (rows === undefined) return null; // the device store answers within a frame

  const empty = dev === "empty" || searchable.length === 0;
  const node = selectedId ? rows.nodes.find((n) => n.id === selectedId) : undefined;
  const areaName = node?.area_id ? String(rows.areas.find((a) => a.id === node.area_id)?.name ?? "") || null : null;

  const sheetHeight = snapHeight(snap, room);
  // The centre sits in the middle of what the sheet leaves, but never so low the ring's top is cut.
  const inset = desktop ? 0 : Math.max(0, Math.min(sheetHeight, stageHeight - 2 * (MOBILE.ring[1] + MOBILE.first / 2 + 12)));

  const panel = node && (
    <NodePanel
      node={node}
      nodes={rows.nodes}
      edges={rows.edges}
      areaName={areaName}
      desktop={desktop}
      focusEdge={focusEdge}
      onSelect={select}
    />
  );

  const canvas = scene && (
    <Suspense fallback={null}>
      <GraphCanvas
        scene={scene}
        selectedId={everything ? null : selectedId}
        palette={palette}
        desktop={desktop}
        insetBottom={inset}
        reducedMotion={reduced}
        expanded={expanded}
        onSelect={(id) => (everything || id !== selectedId ? select(id) : open(id))}
        onOpen={open}
        onExpand={() => setExpanded((e) => !e)}
        onKeep={(edgeId) => void keepWithUndo(edgeId)}
        onDismiss={(edgeId) => void dismissWithUndo(edgeId)}
        onSuggestion={(edgeId) => {
          setFocusEdge(edgeId);
          setSnap("default");
        }}
        onPan={() => !desktop && setSnap("peek")}
        onEscape={() => toolbar.current?.querySelector<HTMLElement>("button")?.focus()}
        renderCard={(edgeId) => {
          if (!selectedId) return null;
          const suggestion = suggestionsFor(selectedId, rows.edges, new Map(rows.nodes.map((n) => [n.id, n]))).find(
            (s) => s.edge.id === edgeId,
          );
          return suggestion ? <SuggestionCard suggestion={suggestion} onTitle={select} /> : null;
        }}
      />
    </Suspense>
  );

  const emptyState = (
    <div className="px-gutter sm:px-10 lg:px-8">
      <EmptyState
      illustration="pebble-and-sapling"
      title="Your brain is quiet for now."
      body="Capture a thought or share a paper and it’ll start to connect."
      action={<Button onClick={() => openCapture({ type: "thought" })}>Capture</Button>}
      />
    </div>
  );

  const scopeSwitch = <ScopeSwitch everything={everything} onScope={scope} />;
  const filterChips = <FilterChips filters={filters} onFilters={changeFilters} areas={rows.areas} desktop={desktop} />;

  if (desktop) {
    return (
      <div className="flex h-dvh min-w-0 flex-col">
        {/* The toolbar runs across the top, over the panel too (the canvas mockup). */}
        <div ref={toolbar} className="flex flex-wrap items-center gap-x-4 gap-y-3 border-b border-line px-8 py-5">
          <h1 className="type-page mr-2">Brain</h1>
          {!empty && (
            <>
              {scopeSwitch}
              {filterChips}
              <SearchField nodes={searchable} onChoose={select} />
            </>
          )}
          <span className="ml-auto flex items-center gap-4">
            <ResearchChip />
            <StatusPill />
          </span>
        </div>
        <div className="flex min-h-0 flex-1">
          <div ref={stageRef} className="relative min-w-0 flex-1">
            {empty ? emptyState : canvas}
            {!empty && <Legend className="absolute bottom-8 left-8" />}
          </div>
          {!empty && (
            <aside
              aria-label="Selected note"
              className="w-[360px] shrink-0 overflow-y-auto border-l border-line bg-surface px-7 pb-10 pt-7 xl:w-[380px]"
            >
              {everything && !node ? null : panel}
            </aside>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100dvh-62px-var(--dock-extra,0px)-env(safe-area-inset-bottom))] flex-col">
      <div ref={toolbar} className="px-gutter pt-[22px] sm:px-10">
        <div className="flex items-center gap-2">
          <h1 className="type-display min-w-0 flex-1">Brain</h1>
          <ResearchChip />
          <IconButton icon="search" label="Search your brain" variant="plain" onClick={() => setSearching(true)} />
          <CaptureButton variant="primary" />
        </div>
        {empty ? (
          <StatusPill className="mt-3" />
        ) : (
          <>
            <div className="mt-3 flex items-center justify-between gap-3">
              {scopeSwitch}
              <StatusPill />
            </div>
            <div className="-mx-gutter mt-2.5 overflow-x-auto px-gutter pb-1">{filterChips}</div>
          </>
        )}
      </div>
      <div ref={stageRef} className="relative min-h-0 flex-1">
        {empty ? emptyState : canvas}
      </div>
      {!empty && node && (
        <GraphSheet snap={snap} room={room} onSnap={setSnap} label={`Selected: ${String(node.title)}`}>
          {panel}
        </GraphSheet>
      )}
      {searching && <SearchScreen nodes={searchable} onChoose={select} onClose={() => setSearching(false)} />}
    </div>
  );
}
