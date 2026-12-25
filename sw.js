// Budget Build service worker: opens fast, works offline for one-phone games,
// and always shows the newest version when the connection is decent.
const CACHE = "bb-v2";
const SHELL = ["/", "/index.html", "/decks.js", "/config.js", "/manifest.webmanifest", "/icon-192.png", "/vendor/supabase.js", "/vendor/qrcode.js", "/vendor/bricolage.woff2"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
const save = (req, res) => { if(res.ok){ const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); } return res; };
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if(req.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/.netlify/")) return;   // online play and AI go straight to the network
  const key = req.mode === "navigate" ? "/index.html" : req;   // ?room=CODE links share one saved page
  // Libraries and the font never change without a new cache name: use the saved copy
  if(url.pathname.startsWith("/vendor/")){ e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => save(req, r)))); return; }
  // Everything else: newest version first. If the network takes over 4 seconds, use the saved copy.
  e.respondWith((async () => {
    const net = fetch(req).then(r => save(key, r)), hit = await caches.match(key);
    if(!hit) return net;
    return Promise.race([net.catch(() => hit), new Promise(r => setTimeout(() => r(hit), 4000))]);
  })());
});
