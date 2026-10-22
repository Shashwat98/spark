import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { VitePWA } from "vite-plugin-pwa";
import { defineConfig } from "vitest/config";

/** Preload the self-hosted fonts (DESIGN.md §9.3) so text doesn't swap visibly on first paint. */
function preloadFonts(): Plugin {
  return {
    name: "spark-preload-fonts",
    apply: "build",
    transformIndexHtml: {
      order: "post",
      handler(_html, ctx) {
        const fonts = Object.keys(ctx.bundle ?? {}).filter((name) => name.endsWith(".woff2"));
        return fonts.map((href) => ({
          tag: "link",
          attrs: { rel: "preload", href: `/${href}`, as: "font", type: "font/woff2", crossorigin: "" },
          injectTo: "head" as const,
        }));
      },
    },
  };
}

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    preloadFonts(),
    // The real manifest (icons, colours, share target) comes in P1-10.
    VitePWA({
      registerType: "autoUpdate",
      manifest: { name: "Spark", short_name: "Spark", display: "standalone" },
      workbox: {
        // Fonts are precached so the app renders offline (CLAUDE.md, UI and design).
        globPatterns: ["**/*.{js,css,html,woff2,svg,webp,png,ico}"],
      },
    }),
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/health": "http://127.0.0.1:8000",
      "/api": "http://127.0.0.1:8000", // every REST endpoint lives under /api (D-038)
    },
  },
  test: {
    environment: "node",
  },
});
