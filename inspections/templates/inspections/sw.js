{% load static %}// Steven & Sons field app service worker.
// Bump CACHE_NAME whenever static files change so phones pick up the new version.
const CACHE_NAME = "ss-inspect-v6";
const APP_SHELL = [
  "/",
  "{% static 'manifest.json' %}",
  "{% static 'js/offline-sync.js' %}",
  "{% static 'vendor/tailwind-browser.js' %}",
  "{% static 'vendor/alpine.min.js' %}",
  "{% static 'vendor/dexie.min.js' %}",
  "{% static 'vendor/signature_pad.min.js' %}",
  "{% static 'icons/icon-192.png' %}",
  "{% static 'icons/icon-512.png' %}",
  "{% static 'icons/apple-touch-icon.png' %}",
  "{% static 'img/logo-300.png' %}"
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // Never cache the API, admin, login or uploaded media.
  if (url.origin !== location.origin || /^\/(api|admin|accounts|media|pdf|p|share|preview)\//.test(url.pathname)) return;

  // Pages: network first (fresh form + session), fall back to the cached form offline.
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req)
        .then((res) => {
          // Only cache the real form, not a redirect to the login page.
          if (res.ok && !res.redirected) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((c) => c.put(url.pathname, copy));
          }
          return res;
        })
        // Offline: the same page as last seen, otherwise the report form.
        .catch(() => caches.match(url.pathname).then((hit) => hit || caches.match("/")))
    );
    return;
  }

  // Static files: cache first.
  event.respondWith(
    caches.match(req).then((cached) => {
      return cached || fetch(req).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, copy));
        }
        return res;
      });
    })
  );
});
