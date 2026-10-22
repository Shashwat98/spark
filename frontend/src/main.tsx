import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { router } from "./app/router.tsx";
import { applyTheme, followSystemTheme } from "./lib/theme.ts";
import "./styles/app.css";

applyTheme();
followSystemTheme();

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
    <RouterProvider router={router} />
  </StrictMode>,
);
