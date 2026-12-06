/* Cache only the public synthetic console shell. Never cache requests with
   query strings, external URLs, API responses, accounts, or conversation state. */
const root = new URL("./", self.location.href);
const prefix = "rcs-public-console:" + root.pathname + ":";
const cacheName = prefix + "2026-12-06-pwa9-role-navigation";
const paths = ["./", "index.html", "portal-v7.css", "portal-v9.js", "pwa.mjs.js", "equipment_ui.js", "manifest.webmanifest", "icon.svg", "icon-maskable.svg"];
const urls = new Set(paths.map(p => new URL(p, root).href));
self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(cacheName);
    await cache.addAll([...urls].map(url => new Request(url, {cache:"reload", credentials:"same-origin"})));
    await self.skipWaiting();
  })());
});
self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith(prefix) && key !== cacheName) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});
self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || !urls.has(request.url)) return;
  event.respondWith((async () => {
    const cache = await caches.open(cacheName);
    if(request.mode==="navigate"){try{const response=await fetch(request,{cache:"no-cache"});if(response.ok)return response;}catch{}}
    const cached = await cache.match(request);
    if (cached) return cached;
    // Do not store runtime responses; only the explicitly versioned shell.
    return fetch(request);
  })());
});
