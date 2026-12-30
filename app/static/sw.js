// Cache only app-shell assets; API and authenticated page responses stay live.
// Keep the shell cache version aligned with the asset URLs below.
const CACHE_NAME = "outfit-maker-shell-v9";
const SHELL_ASSETS = [
  "/static/styles.css?v=9",
  "/static/app.js?v=9",
  "/static/icon-192.png",
  "/static/icon-512.png",
  "/manifest.webmanifest",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Never cache API data, user photos, or authenticated/auth pages.
  if (
    url.pathname.startsWith("/static/sequence/") ||
    url.pathname.startsWith("/api/") ||
    url.pathname.startsWith("/uploads/") ||
    url.pathname === "/login" ||
    url.pathname === "/logout" ||
    url.pathname === "/closet" ||
    url.pathname === "/"
  ) {
    event.respondWith(fetch(request));
    return;
  }

  // Network-first for static shell assets so edits load fresh, with offline fallback.
  event.respondWith(
    fetch(request)
      .then((response) => {
        if (response.ok && url.pathname.startsWith("/static/")) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
        }
        return response;
      })
      .catch(() => caches.match(request))
  );
});
