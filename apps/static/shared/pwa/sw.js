/* Network-only worker: never persist private responses or credentials. */
self.addEventListener('install', function(event) { event.waitUntil(self.skipWaiting()); });
self.addEventListener('activate', function(event) { event.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function(event) {
  if (event.request.mode !== 'navigate' || event.request.method !== 'GET') return;
  event.respondWith(fetch(event.request, {cache:'no-store'}).catch(function() {
    return new Response('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VisionScale offline</title><h1>Connection unavailable</h1><p>Reconnect to access your private workspace. Private information is not stored for offline access.</p><a href="/">Try again</a></html>', {status:503,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'; base-uri 'none'"}});
  }));
});
