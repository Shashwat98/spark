import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    // Stub only. The real manifest (icons, colours, share target) and precaching
    // of the shell and fonts come in P1-10.
    VitePWA({
      registerType: "autoUpdate",
      manifest: { name: "Spark", short_name: "Spark", display: "standalone" },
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
