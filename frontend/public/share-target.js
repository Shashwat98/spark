/*
 * Android "Share → Spark" (SCREENS.md §3.1, §3.4). The manifest's share_target posts the
 * shared title, text, url and files to /share-target. This runs inside the service worker
 * (added to the generated one with Workbox's importScripts), so it works offline: it keeps
 * what was shared in Cache Storage and sends the app to "/", which opens quick capture
 * pre-filled (src/features/capture/openers.ts). Files are only described for now; PDF
 * capture needs Phase 2's file storage (D-022).
 */
self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.pathname !== "/share-target") return;
  event.respondWith(
    (async () => {
      try {
        const form = await event.request.formData();
        const text = (name) => {
          const value = form.get(name);
          return typeof value === "string" ? value : "";
        };
        const files = form
          .getAll("files")
          .filter((f) => typeof f !== "string")
          .map((f) => ({ name: f.name, type: f.type, size: f.size }));
        const shared = { title: text("title"), text: text("text"), url: text("url"), files };
        const cache = await caches.open("spark-share");
        await cache.put(
          "/share-target/pending",
          new Response(JSON.stringify(shared), { headers: { "content-type": "application/json" } }),
        );
      } catch (error) {
        console.error("Spark couldn't read the share", error);
      }
      return Response.redirect("/", 303);
    })(),
  );
});
