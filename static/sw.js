/**
 * Kaveri Foods ERP - Progressive Web App Service Worker
 * Version: kaveri-v1.0.0
 * 
 * Rules:
 * - Pre-caches only static assets and the generic /offline/ page.
 * - Authenticated HTML is NEVER cached (network-only with /offline/ fallback).
 * - Stale-while-revalidate for /static/ assets.
 * - Listens for SKIP_WAITING to activate immediately on user refresh.
 * - Listens for LOGOUT_PURGE to wipe caches on session logout.
 */

const CACHE_NAME = 'kaveri-static-v1.1.2';
const OFFLINE_URL = '/offline/';

const PRECACHE_ASSETS = [
  OFFLINE_URL,
  '/static/css/tokens.css',
  '/static/css/fonts.css',
  '/static/css/motion.css',
  '/static/dist/app.css',
  '/static/manifest.webmanifest',
  '/static/img/icons/icon-192.png',
  '/static/img/icons/icon-512.png',
  '/static/img/icons/icon-512-maskable.png',
  '/static/img/icons/icon.svg',
  '/static/img/generated/factory_production.webp',
  '/static/video/factory_bg_poster.webp',
  '/static/video/factory_bg.webm',
  '/static/video/factory_bg.mp4',
  '/static/img/dragon/robot_avatar.png',
  '/static/vendor/htmx.min.js',
  '/static/vendor/alpine.min.js',
  '/static/js/app.js',
];

// Install: precache offline shell and core assets
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      console.log('[SW] Precaching core assets');
      // Use individual puts so a single missing asset doesn't abort install
      for (const url of PRECACHE_ASSETS) {
        try {
          const res = await fetch(url, { cache: 'no-cache' });
          if (res.ok) {
            await cache.put(url, res);
          }
        } catch (err) {
          console.warn('[SW] Could not precache:', url, err.message);
        }
      }
    })
  );
});

// Activate: clean up old caches
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys.map((key) => {
          if (key !== CACHE_NAME) {
            console.log('[SW] Deleting old cache:', key);
            return caches.delete(key);
          }
        })
      )
    ).then(() => self.clients.claim())
  );
});

// Fetch handler
self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);

  // Ignore non-GET requests (e.g. POST orders or forms)
  if (request.method !== 'GET') {
    return;
  }

  // Offline fallback page request: Cache-First
  if (url.pathname === OFFLINE_URL) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const cached = await cache.match(OFFLINE_URL);
        if (cached) return cached;
        return fetch(request);
      })
    );
    return;
  }

  // HTML navigation requests: Network-First / Network-Only with /offline/ fallback
  if (request.mode === 'navigate' || request.headers.get('accept')?.includes('text/html')) {
    event.respondWith(
      fetch(request)
        .catch(async () => {
          console.log('[SW] Network navigation failed; serving offline fallback');
          const cache = await caches.open(CACHE_NAME);
          const cachedOffline = await cache.match(OFFLINE_URL);
          return cachedOffline || new Response(
            '<html><body style="font-family:sans-serif;padding:2rem;text-align:center;"><h2>You are offline</h2><p>Please check your connection and retry.</p></body></html>',
            { headers: { 'Content-Type': 'text/html' } }
          );
        })
    );
    return;
  }

  // Video & Media assets: Handle range requests and offline cache fallback
  if (url.pathname.startsWith('/static/video/') || url.pathname.endsWith('.webm') || url.pathname.endsWith('.mp4')) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const cleanRequest = new Request(url.pathname, { method: 'GET' });
        const cachedResponse = await cache.match(cleanRequest) || await cache.match(request);
        if (cachedResponse) {
          return cachedResponse;
        }
        return fetch(request).then((networkResponse) => {
          if (networkResponse.ok || networkResponse.status === 206) {
            fetch(cleanRequest).then(res => {
              if (res.ok) cache.put(cleanRequest, res);
            }).catch(() => { });
          }
          return networkResponse;
        }).catch(async () => {
          const poster = await cache.match('/static/video/factory_bg_poster.webp');
          return poster || new Response('', { status: 404 });
        });
      })
    );
    return;
  }

  // Static assets: Stale-While-Revalidate
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const cachedResponse = await cache.match(request);
        const fetchPromise = fetch(request).then((networkResponse) => {
          if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
          }
          return networkResponse;
        }).catch(() => null);

        return cachedResponse || fetchPromise;
      })
    );
    return;
  }

  // Default: direct fetch
  event.respondWith(fetch(request));
});

// Message handler for updates and logout
self.addEventListener('message', (event) => {
  if (!event.data) return;

  if (event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }

  if (event.data.type === 'LOGOUT_PURGE') {
    event.waitUntil(
      caches.keys().then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
        .then(() => {
          console.log('[SW] All caches purged on logout');
        })
    );
  }
});
