/**
 * The app shell (SCREENS.md §0, DESIGN.md §5 and §8). Phones and tablets: one column with
 * the tab bar fixed at the bottom in its own region. Desktop (≥ 1024): a left rail.
 * The papyrus layer sits behind everything; the toast region is shared by every screen.
 */

import { Outlet } from "@tanstack/react-router";
import { useEffect } from "react";

import { PaperTexture } from "../components/PaperTexture";
import { Rail, TabBar } from "../components/TabBar";
import { ToastRegion } from "../components/Toast";
import { watchLaptop } from "../lib/connection";
import { requestPersistentStorage } from "../lib/storage";

// Dev-only: ?texture=off renders without the papyrus layer, to measure what it costs.
const texture = !(import.meta.env.DEV && new URLSearchParams(location.search).get("texture") === "off");

export function AppShell() {
  useEffect(() => watchLaptop(), []);
  useEffect(() => {
    void requestPersistentStorage();
  }, []);

  return (
    <>
      {texture && <PaperTexture />}
      <div className="lg:flex">
        <aside className="sticky top-0 hidden h-dvh shrink-0 border-r border-line lg:block">
          <Rail />
        </aside>
        <main className="min-w-0 flex-1 px-gutter pb-[calc(62px+env(safe-area-inset-bottom)+24px)] sm:px-10 lg:px-10 lg:pb-16 xl:px-14">
          <div className="mx-auto max-w-[680px] lg:mx-0">
            <Outlet />
          </div>
        </main>
      </div>
      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-paper pb-[env(safe-area-inset-bottom)] lg:hidden">
        <TabBar />
      </div>
      <ToastRegion />
    </>
  );
}
