// sw.js — Antigravity Service Worker v2 (Production PWA Architecture)
// ====================================================================
//
// CACHE STRATEGY MAP:
//   Navigation (.html, /)     → Network First  (always fresh when online)
//   Static assets (css/js/img) → Cache First    (instant load, updated on SW upgrade)
//   API GET requests           → Stale-While-Revalidate (instant + background refresh)
//   POST/PUT/DELETE            → Passthrough    (never cached)
//   Cross-origin               → Passthrough    (never cached)
//
// UPDATE LIFECYCLE:
//   Install  → precache static shell + skipWaiting()
//   Activate → delete old caches + clients.claim()
//   Message  → SKIP_WAITING triggers immediate activation
//
// ====================================================================

const CACHE_VERSION = 'v4';  // bumped: correct offline.html cache key
const STATIC_CACHE = `antigravity-static-${CACHE_VERSION}`;
const API_CACHE = `antigravity-api-${CACHE_VERSION}`;

// ─── Backend API origin (cross-origin from the frontend) ─────────────────────
// The backend runs on a different origin so we must explicitly allow it.
// Falls back to localhost:8000 for local dev.
const API_ORIGINS = [
    'http://127.0.0.1:8000',
    'http://localhost:8000',
    'https://adance-cache.onrender.com',
];

function isAPIOrigin(url) {
    return API_ORIGINS.some(origin => url.startsWith(origin));
}

// ─── Precache Manifest ───────────────────────────────────────────
// These URLs are fetched and cached on install. HTML pages are included
// so they're available as offline fallbacks, but they are NOT served
// via cache-first during normal navigation (see fetch handler).
const PRECACHE_URLS = [
    './',
    './index.html',
    './product-detail.html',
    './offline.html',
    './dashboard.html',
    './styles.css',
    './app.js',
    './product-detail.js',
];

// ─── Request Classification ──────────────────────────────────────

function isAPIRequest(url) {
    // Backend API endpoints — routed to stale-while-revalidate.
    // Only match paths that are clearly API calls, not page navigations.
    const path = new URL(url).pathname;
    return path.startsWith('/search') || path.startsWith('/product/');
}

function isStaticAsset(url) {
    // Immutable-ish assets that benefit from cache-first.
    // IMPORTANT: .html is NOT here — HTML uses network-first.
    const path = new URL(url).pathname;
    return /\.(css|js|png|jpg|jpeg|gif|svg|ico|webp|woff2?|ttf|eot)$/i.test(path);
}


// ====================================================================
// INSTALL — Precache static shell, skip waiting immediately
// ====================================================================
self.addEventListener('install', (event) => {
    console.log(`[SW] Installing ${CACHE_VERSION}`);

    event.waitUntil(
        caches.open(STATIC_CACHE)
            .then(async (cache) => {
                console.log('[SW] Pre-caching static shell');

                // Resilient per-URL caching: a single 404 won't abort the
                // entire install (unlike atomic cache.addAll).
                const results = await Promise.allSettled(
                    PRECACHE_URLS.map(async (url) => {
                        try {
                            const response = await fetch(url);
                            if (response.ok) {
                                await cache.put(url, response);
                                console.log(`[SW]   ✅ Cached: ${url}`);
                            } else {
                                console.warn(`[SW]   ⚠️ Skipped (HTTP ${response.status}): ${url}`);
                            }
                        } catch (err) {
                            console.warn(`[SW]   ❌ Failed: ${url} — ${err.message}`);
                        }
                    })
                );
                const ok = results.filter(r => r.status === 'fulfilled').length;
                console.log(`[SW] Pre-cached ${ok}/${PRECACHE_URLS.length} URLs`);
            })
            // Activate immediately — don't wait for tabs to close.
            .then(() => self.skipWaiting())
    );
});


// ====================================================================
// ACTIVATE — Clean up old versioned caches, claim all clients
// ====================================================================
self.addEventListener('activate', (event) => {
    console.log(`[SW] Activating ${CACHE_VERSION}`);

    event.waitUntil(
        caches.keys()
            .then((cacheNames) => {
                return Promise.all(
                    cacheNames
                        .filter((name) => {
                            // Delete any antigravity cache from a previous version
                            return name.startsWith('antigravity-') &&
                                name !== STATIC_CACHE &&
                                name !== API_CACHE;
                        })
                        .map((name) => {
                            console.log(`[SW] 🗑️ Deleting old cache: ${name}`);
                            return caches.delete(name);
                        })
                );
            })
            // Take control of all open tabs immediately — no reload needed
            // for the SW to start intercepting fetches.
            .then(() => self.clients.claim())
    );
});


// ====================================================================
// FETCH — Route every request to the correct strategy
// ====================================================================
//
// Order matters. The first matching rule wins.
//
//   1. Non-GET           → passthrough (POST, PUT, DELETE never cached)
//   2. Cross-origin      → passthrough (Google Fonts, Unsplash, CDN images)
//   3. Navigation        → networkFirst (fresh HTML when online, offline.html when not)
//   4. API GET           → staleWhileRevalidate (instant + background refresh)
//   5. Static asset      → cacheFirst (CSS, JS, images, fonts)
//   6. Everything else   → network only
//
// ====================================================================
self.addEventListener('fetch', (event) => {
    const { request } = event;

    // 1. Never cache non-GET requests
    if (request.method !== 'GET') {
        return; // Browser handles normally
    }

    // 2a. API requests from our backend (cross-origin) → Stale-While-Revalidate
    //     ✅ FIXED: Check API origin BEFORE the cross-origin passthrough block.
    //     Previously this was AFTER line 144, so API calls were always skipped.
    if (isAPIOrigin(request.url) && isAPIRequest(request.url)) {
        console.log(`[SW] API (cross-origin) → staleWhileRevalidate: ${request.url}`);
        event.respondWith(staleWhileRevalidate(request, API_CACHE));
        return;
    }

    // 2b. Skip all other cross-origin requests (Google Fonts, CDN images, etc.)
    if (!request.url.startsWith(self.location.origin)) {
        return;
    }

    // 3. Navigation requests (HTML pages) → Network First
    //    request.mode === 'navigate' is the standard way to detect
    //    top-level page navigations, regardless of URL pattern.
    if (request.mode === 'navigate') {
        console.log(`[SW] Navigate → networkFirst: ${request.url}`);
        event.respondWith(networkFirst(request));
        return;
    }

    // 4. Same-origin API requests → Stale-While-Revalidate
    if (isAPIRequest(request.url)) {
        console.log(`[SW] API → staleWhileRevalidate: ${request.url}`);
        event.respondWith(staleWhileRevalidate(request, API_CACHE));
        return;
    }

    // 5. Static assets → Cache First
    if (isStaticAsset(request.url)) {
        event.respondWith(cacheFirst(request, STATIC_CACHE));
        return;
    }

    // 6. Everything else → network only (no caching)
    return;
});


// ====================================================================
// STRATEGY: Network First (for HTML navigation)
// ====================================================================
// Always try the network. Cache the response for offline fallback.
// If network fails AND this is a navigation, serve offline.html.
//
// Why not cache-first for HTML:
//   Cache-first serves stale HTML even when online. Users won't see
//   new deployments until the SW itself updates and clears the cache.
//   Network-first ensures fresh content on every load.
// ====================================================================
async function networkFirst(request) {
    const cache = await caches.open(STATIC_CACHE);

    try {
        const networkResponse = await fetch(request);

        if (networkResponse.ok) {
            // Cache a clone so this page is available offline next time
            cache.put(request, networkResponse.clone());
        }

        return networkResponse;
    } catch (err) {
        console.warn(`[SW] Network failed for navigation: ${request.url}`);

        // Try serving the cached version of this exact page
        const cachedPage = await cache.match(request);
        if (cachedPage) {
            console.log(`[SW] Serving cached page: ${request.url}`);
            return cachedPage;
        }

        // ✅ Broadcast NETWORK_OFFLINE to all open tabs/pages so they can
        //    redirect to offline.html while already on the page (hotspot off etc.)
        self.clients.matchAll({ includeUncontrolled: true, type: 'window' })
            .then(clients => {
                clients.forEach(client => client.postMessage({ type: 'NETWORK_OFFLINE' }));
            });

        // Last resort: serve the precached offline page
        // Cache keys are FULL URLs, e.g. http://127.0.0.1:5500/offline.html
        console.log('[SW] Serving offline.html fallback');
        const offlineUrl = new URL('./offline.html', self.location.origin + '/');
        const offlinePage = await caches.match(offlineUrl.href);
        return offlinePage || new Response('<h1 style="font-family:sans-serif;color:#e2e8f0;background:#0a0a0f;padding:40px">You are offline.<br><a href="./offline.html" style="color:#818cf8">View offline page</a></h1>', {
            status: 503,
            statusText: 'Service Unavailable',
            headers: { 'Content-Type': 'text/html' },
        });
    }
}


// ====================================================================
// STRATEGY: Stale-While-Revalidate (for API GET requests)
// ====================================================================
// Return the cached version instantly, then update the cache in the
// background with a fresh network response.
//
// Benefits:
//   - 0ms perceived latency for repeat requests
//   - Cache stays fresh for the NEXT request
//   - Works offline (serves last successful response)
// ====================================================================
async function staleWhileRevalidate(request, cacheName) {
    const cache = await caches.open(cacheName);
    const cachedResponse = await cache.match(request);

    // Fire off a background fetch (don't block on it if we have cache)
    const fetchPromise = fetch(request)
        .then((networkResponse) => {
            if (networkResponse && networkResponse.ok) {
                cache.put(request, networkResponse.clone());
            }
            return networkResponse;
        })
        .catch((err) => {
            console.warn(`[SW] Background fetch failed: ${request.url}`, err.message);
            return null;
        });

    // If we have a cached version, return it immediately
    if (cachedResponse) {
        console.log(`[SW] Serving stale: ${request.url}`);
        return cachedResponse;
    }

    // No cache — must wait for network
    console.log(`[SW] API cache miss, fetching: ${request.url}`);
    const networkResponse = await fetchPromise;

    if (networkResponse) {
        return networkResponse;
    }

    // Both cache and network failed
    return new Response(JSON.stringify({ error: 'Offline', detail: 'No cached data available' }), {
        status: 503,
        statusText: 'Service Unavailable',
        headers: { 'Content-Type': 'application/json' },
    });
}


// ====================================================================
// STRATEGY: Cache First (for static assets)
// ====================================================================
// Check cache first. If not found, fetch from network and cache it.
// Static assets (CSS, JS, images, fonts) rarely change mid-session,
// and are refreshed when the SW version bumps and precache runs.
// ====================================================================
async function cacheFirst(request, cacheName) {
    const cache = await caches.open(cacheName);
    const cachedResponse = await cache.match(request);

    if (cachedResponse) {
        return cachedResponse;
    }

    // Not in cache — fetch, cache, and return
    try {
        const networkResponse = await fetch(request);
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        return networkResponse;
    } catch (err) {
        console.warn(`[SW] Static asset fetch failed: ${request.url}`);
        return new Response('', { status: 503, statusText: 'Service Unavailable' });
    }
}


// ====================================================================
// MESSAGE HANDLER — Frontend ↔ SW communication
// ====================================================================
self.addEventListener('message', (event) => {
    const { type } = event.data || {};

    // ── Lifecycle: Frontend asks the waiting SW to activate ──
    if (type === 'SKIP_WAITING') {
        console.log('[SW] Received SKIP_WAITING — activating immediately');
        self.skipWaiting();
        return;
    }

    // ── Cache operations (used by app UI buttons) ──
    if (type === 'CLEAR_API_CACHE') {
        caches.delete(API_CACHE).then(() => {
            console.log('[SW] API cache cleared');
            event.ports[0]?.postMessage({ status: 'ok' });
        });
    }

    if (type === 'CLEAR_ALL_CACHES') {
        caches.keys()
            .then((names) => Promise.all(names.map((n) => caches.delete(n))))
            .then(() => {
                console.log('[SW] All caches cleared');
                event.ports[0]?.postMessage({ status: 'ok' });
            });
    }

    if (type === 'GET_CACHE_STATS') {
        Promise.all([
            caches.open(STATIC_CACHE).then((c) => c.keys()),
            caches.open(API_CACHE).then((c) => c.keys()),
        ]).then(([staticKeys, apiKeys]) => {
            event.ports[0]?.postMessage({
                version: CACHE_VERSION,
                static: staticKeys.length,
                api: apiKeys.length,
            });
        });
    }
});
