/**
 * The app shell (SCREENS.md §0, DESIGN.md §5 and §8). Phones and tablets: one column with
 * the tab bar fixed at the bottom in its own region. Desktop (≥ 1024): a left rail.
 * The papyrus layer sits behind everything; the toast region is shared by every screen.
 */

import { Outlet, useRouterState } from "@tanstack/react-router";
import { useEffect, useLayoutEffect, useState } from "react";

import { PaperTexture } from "../components/PaperTexture";
import { Rail, TabBar } from "../components/TabBar";
import { ToastRegion } from "../components/Toast";
import { watchAi } from "../lib/aiStatus";
import { watchLaptop } from "../lib/connection";
import { inJournal, journalDark } from "../lib/journal";
import { forceTheme } from "../lib/theme";
import { LoadingScreen } from "../features/loader/LoadingScreen";
import { useLoadingGate } from "../features/loader/useLoadingGate";
import { COLD_START_HOLD_MS, coldStartSplash, removeSplash } from "../lib/splash";
import { appReady } from "../lib/startup";
import { getSyncEngine } from "../lib/sync";
import { requestPersistentStorage } from "../lib/storage";
import { CaptureButton } from "../features/capture/CaptureButton";
import { CaptureSheet } from "../features/capture/CaptureSheet";
import { useCaptureShortcuts, useShareTarget } from "../features/capture/openers";
import { DockContext } from "./dock";

// Dev-only switches: ?texture=off renders without the papyrus layer (to measure its cost);
// ?loader=show or ?loader=still keeps the loader up until tapped (for screenshots and recordings);
// ?loader=off skips the cold-start loader (index.html honours it in any build).
const devParams = new URLSearchParams(import.meta.env.DEV ? location.search : "");
const texture = devParams.get("texture") !== "off";
const forcedLoader = devParams.get("loader");

export function AppShell() {
  useEffect(() => watchLaptop(), []);
  useEffect(() => watchAi(), []);
  useEffect(() => {
    void requestPersistentStorage();
  }, []);
  useEffect(() => {
    const engine = getSyncEngine();
    engine.start();
    return () => engine.stop();
  }, []);
  useCaptureShortcuts();
  useShareTarget();
  // Sisyphus on every cold start, taking over from index.html's first frame (D-058). With
  // "Sisyphus when Spark opens" off, he shows only if starting is slow (D-035).
  const [splash] = useState(coldStartSplash);
  const coldStart = useLoadingGate(
    appReady(),
    splash ? { immediate: { shownAt: splash.shownAt, holdMs: COLD_START_HOLD_MS } } : {},
  );
  // The first commit has drawn the loader (or the app) in the frame's place: drop the frame.
  useLayoutEffect(removeSplash, []);
  const [forced, setForced] = useState(forcedLoader === "show" || forcedLoader === "still");
  const [dock, setDock] = useState<HTMLDivElement | null>(null);
  // Today is two columns from tablet width (DESIGN.md §8); reading screens stay at 680 px.
  // The Brain graph and the calendar grid fill the main area and set their own gutters (DESIGN.md §8).
  const path = useRouterState({ select: (s) => s.location.pathname });
  const wide = path === "/";
  const bleed = path === "/brain" || path === "/calendar";
  // The journal's editor is distraction-free: no tab bar on phones (SCREENS §9.2).
  // The goal guide is full screen too (SCREENS §10.2).
  const writing = path.startsWith("/journal/") || /^\/goals\/[^/]+\/guide$/.test(path);
  // "Always dark in Journal" (D-083): the Journal tab is dark whatever the theme.
  useEffect(() => {
    forceTheme(inJournal(path) && journalDark() ? "dark" : null);
  }, [path]);

  if (coldStart.visible || forced) {
    return (
      <>
        {texture && <PaperTexture />}
        <LoadingScreen
          still={forcedLoader === "still" ? true : undefined}
          fromSplash={Boolean(splash)}
          onDismiss={() => {
            coldStart.dismiss();
            setForced(false);
          }}
        />
      </>
    );
  }

  return (
    <DockContext.Provider value={dock}>
      {texture && <PaperTexture />}
      <a
        href="#main"
        className="sr-only type-body-s focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-surface-solid focus:px-5 focus:py-3 focus:shadow-e1"
      >
        Skip to content
      </a>
      <div className="lg:flex">
        <aside className="sticky top-0 hidden h-dvh shrink-0 border-r border-line lg:block">
          <Rail />
          <div className="flex justify-center pt-4">
            <CaptureButton />
          </div>
        </aside>
        {bleed ? (
          <main id="main" tabIndex={-1} className="min-w-0 flex-1 outline-none">
            <Outlet />
          </main>
        ) : (
          <main id="main" tabIndex={-1} className="min-w-0 flex-1 outline-none px-gutter pb-[calc(62px+var(--dock-extra,0px)+env(safe-area-inset-bottom)+24px)] sm:px-10 lg:px-10 lg:pb-16 xl:px-14">
            <div className={`mx-auto lg:mx-0 ${wide ? "max-w-[680px] sm:max-w-[1040px]" : "max-w-[680px]"}`}>
              <Outlet />
            </div>
          </main>
        )}
      </div>
      <div
        className={`fixed inset-x-0 bottom-0 z-20 border-t border-line bg-paper pb-[env(safe-area-inset-bottom)] lg:hidden ${writing ? "hidden" : ""}`}
      >
        <div ref={setDock} />
        <TabBar />
      </div>
      <ToastRegion />
      <CaptureSheet />
    </DockContext.Provider>
  );
}
