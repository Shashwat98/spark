import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { router } from "./app/router.tsx";
import { applyTheme, followSystemTheme } from "./lib/theme.ts";
import "./styles/app.css";

applyTheme();
followSystemTheme();

// For laptop-only data (settings, session). Synced data is read from Dexie instead.
// Fail fast: the status pill already says when the laptop is away.
const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, networkMode: "always", staleTime: 30_000 } },
});

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root element");

// Dev-only console handle for manual sync tests: window.spark.repo.create("events", …).
if (import.meta.env.DEV) {
  void Promise.all([import("./lib/repo.ts"), import("./lib/sync.ts"), import("./lib/db.ts")]).then(
    ([repo, sync, db]) => {
      Object.assign(window, { spark: { repo, sync: sync.getSyncEngine(), db: db.getDB() } });
    },
  );
}

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
);
