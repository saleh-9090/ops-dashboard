// NazarickHQ Ops — minimal service worker
// Pass-through network strategy. We register so the PWA is installable;
// we intentionally don't cache data responses since the whole dashboard is live state.

const CACHE = "nazarickhq-shell-v1";
const SHELL = ["/static/favicon.svg", "/static/manifest.webmanifest"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  // Only cache same-origin static assets; everything else goes to the network.
  if (event.request.method === "GET" && url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.match(event.request).then((hit) => hit || fetch(event.request))
    );
  }
});
