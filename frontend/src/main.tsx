import { StrictMode, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.tsx";
import { PaperTexture } from "./components/PaperTexture.tsx";
import { applyTheme, followSystemTheme } from "./lib/theme.ts";
import "./styles/app.css";

applyTheme();
followSystemTheme();

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root element");

// TODO(P1-10): real routing comes with the app shell. Until then, the dev-only styleguide
// is picked by path and never included in production builds.
const Styleguide = import.meta.env.DEV
  ? lazy(() => import("./features/styleguide/Styleguide.tsx"))
  : null;
const page =
  Styleguide && location.pathname === "/styleguide" ? (
    <Suspense>
      <Styleguide />
    </Suspense>
  ) : (
    <App />
  );

// Dev-only: ?texture=off renders without the papyrus layer, to measure what it costs.
const texture = !(import.meta.env.DEV && new URLSearchParams(location.search).get("texture") === "off");

createRoot(root).render(
  <StrictMode>
    {texture && <PaperTexture />}
    {page}
  </StrictMode>,
);
