// ANKO offline layer (formerly Sankofa; cache names keep the old name) (hosted only; not registered on localhost).
// Own files: network first, so updates arrive when online; cached copy offline.
// Pyodide and fonts: cached after first use, so drills grade with no signal.
// The Anthropic API is never cached. Bump VERSION to refresh the cache.
const VERSION = 'sankofa-10';
const FILES = ['./', './ANKO_Hub.html', './ANKO_Practice.html', './AaE_Dashboard.html', './AaE_Drill_Engine.html',
  './Sankofa_Transfer.html', './manifest.webmanifest', './icons/icon-180.png', './icons/icon-512.png'];
const RUNTIME = 'sankofa-runtime-1';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== RUNTIME)
    .map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.hostname === 'api.anthropic.com') return;
  const library = url.hostname === 'cdn.jsdelivr.net' && url.pathname.startsWith('/pyodide/');
  const fonts = url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  if (library || fonts) {
    e.respondWith(caches.open(RUNTIME).then(c => c.match(req).then(hit => hit || fetch(req).then(r => {
      if (r.ok || r.type === 'opaque') c.put(req, r.clone()); return r; }))));
    return;
  }
  if (url.origin !== location.origin) return;
  e.respondWith(fetch(req).then(r => {
    if (r.ok) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
    return r;
  }).catch(() => caches.match(req, {ignoreSearch: true}).then(m => m || (req.mode === 'navigate' ? caches.match('./AaE_Dashboard.html') : Response.error()))));
});
