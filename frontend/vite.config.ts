import { readFileSync } from "node:fs";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { VitePWA } from "vite-plugin-pwa";
import { defineConfig } from "vitest/config";

import { splashSvg } from "./src/features/loader/splashMarkup.ts";

// Where the dev server's proxy finds the API (another port for a throwaway database, P1-19).
const api = process.env.SPARK_API ?? "http://127.0.0.1:8000";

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

/** Inline Sisyphus's first frame into index.html, so he's there before the app loads (D-058). */
function splashFrame(): Plugin {
  const frame = new URL("./src/assets/sisyphus/sisyphus-frame-1-contact.svg", import.meta.url);
  return {
    name: "spark-splash-frame",
    transformIndexHtml: (html) => html.replace("<!-- splash-frame -->", splashSvg(readFileSync(frame, "utf8"))),
  };
}

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    preloadFonts(),
    splashFrame(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["icons/favicon.svg", "icons/favicon.ico", "icons/apple-touch-icon.png"],
      manifest: {
        id: "/",
        name: "Spark",
        short_name: "Spark",
        description: "A calm companion for tracking, ideas and reflection.",
        start_url: "/",
        scope: "/",
        display: "standalone",
        // The loader's paper, so Android's splash hands over seamlessly (DESIGN_WORKFLOW).
        background_color: "#EAD5AC",
        theme_color: "#EAD5AC",
        // The app icon "A · Literal" (D-058); exactly as in design/icons/README.md.
        icons: [
          { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
          { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
          { src: "/icons/icon-maskable-192.png", sizes: "192x192", type: "image/png", purpose: "maskable" },
          { src: "/icons/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
          { src: "/icons/icon-monochrome-512.png", sizes: "512x512", type: "image/png", purpose: "monochrome" },
        ],
        // "Share → Spark" (SCREENS.md §3.1). Handled offline by the service worker in P1-16.
        share_target: {
          action: "/share-target",
          method: "POST",
          enctype: "multipart/form-data",
          params: {
            title: "title",
            text: "text",
            url: "url",
            files: [{ name: "files", accept: ["application/pdf"] }],
          },
        },
      },
      workbox: {
        // The shell and fonts are precached, so the app opens offline after the first visit.
        globPatterns: ["**/*.{js,css,html,woff2,svg,webp,png,ico}"],
        navigateFallback: "/index.html",
        // Android "Share → Spark" posts here; the worker keeps the share, offline (P1-16).
        importScripts: ["share-target.js"],
        navigateFallbackDenylist: [/^\/api\//, /^\/health/, /^\/share-target/, /^\/docs/, /^\/openapi\.json/],
      },
    }),
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/health": api,
      "/api": api, // every REST endpoint lives under /api (D-038)
    },
  },
  test: {
    environment: "node",
  },
});
