const CACHE_NAME = 'himigtube-newyear-v2.1.0';
const STATIC_ASSETS = [
    '/static/converter/css/newyear-theme.css',
    '/static/converter/css/styles.css',
    '/static/converter/css/loading-screen.css',
    '/static/converter/css/process.css',
    '/static/converter/css/pwa-styles.css',
    '/static/converter/js/fireworks.js',
    '/static/converter/js/script.js',
    '/static/converter/js/pwa.js',
    '/static/converter/logo/logo.png',
    '/static/converter/manifest.json'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS)).catch(() => Promise.resolve())
    );
    self.skipWaiting();
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
        )
    );
    self.clients.claim();
});

self.addEventListener('fetch', (event) => {
    if (event.request.method !== 'GET') return;
    const url = new URL(event.request.url);
    if (url.origin !== self.location.origin) return;

    if (url.pathname.startsWith('/static/')) {
        event.respondWith(
            caches.match(event.request).then((cached) => cached || fetch(event.request))
        );
    }
});
