// ❄️ HimigTube Service Worker — 1st Anniversary · Christmas Edition 2026 (v2.0.3)
const CACHE_NAME = 'himigtube-christmas-v2.0.3-r4';
const urlsToCache = [
  '/home/',
  '/static/converter/css/christmas-theme.css',
  '/static/converter/css/styles.css',
  '/static/converter/css/process.css',
  '/static/converter/css/loading-screen.css',
  '/static/converter/css/pwa-styles.css',
  '/static/converter/js/script.js',
  '/static/converter/js/pwa.js',
  '/static/converter/logo/logo.png',
  '/static/converter/manifest.json'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(urlsToCache))
      .then(() => self.skipWaiting())
  );
});

// Clean up all outdated caches immediately
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) =>
      Promise.all(
        cacheNames
          .filter((name) => name !== CACHE_NAME)
          .map((name) => caches.delete(name))
      )
    ).then(() => self.clients.claim())
  );
});

// Network-first for HTML, CSS, and JS so UI updates always appear immediately;
// cache-first only for heavy static images/icons.
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  const requestUrl = new URL(event.request.url);
  if (requestUrl.origin !== self.location.origin) return;

  // Never cache dynamic API or download endpoints
  if (requestUrl.pathname.startsWith('/api/') || requestUrl.pathname.startsWith('/download/')) {
    return;
  }

  const isFreshAsset =
    event.request.mode === 'navigate' ||
    event.request.destination === 'document' ||
    event.request.destination === 'style' ||
    event.request.destination === 'script' ||
    requestUrl.pathname.endsWith('.css') ||
    requestUrl.pathname.endsWith('.js');

  if (isFreshAsset) {
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          if (response && response.status === 200 && response.type === 'basic' && !requestUrl.search) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
          }
          return response;
        })
        .catch(() =>
          caches.match(event.request).then((cached) => {
            if (cached) return cached;
            if (event.request.destination === 'document') {
              return caches.match('/home/') || new Response(
                '<h1>❄️ Offline</h1><p>HimigTube needs an internet connection to search for music.</p>',
                { headers: { 'Content-Type': 'text/html' } }
              );
            }
          })
        )
    );
    return;
  }

  // Cache-first for logos/icons/images
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((response) => {
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response;
        }
        const copy = response.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        return response;
      });
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil(clients.openWindow('/home/'));
});
