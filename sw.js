// Service worker for the BankNoteLite Netlify/Vercel landing page.
// This is NOT the Streamlit app itself — it only caches this tiny redirect
// page's own shell (manifest + icons) so the page is installable / works offline
// as a "launcher" while it redirects to the live Streamlit app.
const CACHE = "banknotelite-landing-v1";
const SHELL_ASSETS = [
  "/",
  "/index.html",
  "/manifest.json",
  "/icon-192.png",
  "/icon-512.png",
  "/icon-maskable-512.png",
  "/apple-touch-icon.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL_ASSETS)).catch(() => {})
  );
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
  if (SHELL_ASSETS.includes(url.pathname)) {
    event.respondWith(
      caches.match(event.request).then((cached) => cached || fetch(event.request))
    );
  }
  // Everything else (e.g. the external streamlit.app redirect target) goes straight
  // to the network — this worker never caches or intercepts the real app's traffic.
});
