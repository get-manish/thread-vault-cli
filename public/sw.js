/* Thread Vault CLI Docs — Service Worker */
const CACHE_NAME = 'thread-vault-docs-v0.1';
const STATIC_ASSETS = [
  './',
  './index.html',
  './downloads.html',
  './docs/quickstart.html',
  './docs/authentication.html',
  './docs/usage.html',
  './docs/architecture.html',
  './docs/platform-setup.html',
  './docs/faq.html',
  './docs/troubleshooting.html',
  './docs/privacy.html',
  './assets/css/main.css',
  './assets/js/main.js',
  './manifest.json',
  './assets/img/icon-192.svg',
  './assets/img/icon-192.png',
  './assets/img/icon-512.svg',
  './assets/img/icon-512.png',
  './assets/img/apple-touch-icon.png',
  './assets/img/favicon-16x16.png',
  './assets/img/favicon-32x32.png',
  './favicon.ico'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      const cachePromises = STATIC_ASSETS.map(url => {
        return fetch(url).then(response => {
          if (!response.ok) {
            throw new Error(`Request for ${url} failed with status ${response.status}`);
          }
          // If the response is redirected, clean it to allow safe caching
          const responseToCache = response.redirected ? cleanResponse(response) : response;
          return cache.put(url, responseToCache);
        }).catch(err => {
          console.warn(`Failed to cache ${url} during install:`, err);
        });
      });
      return Promise.all(cachePromises);
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);
  
  // Only handle same-origin requests
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    caches.match(event.request).then(cached => {
      if (cached) return cached;

      // Clean URL support: if no file extension, try matching with '.html'
      if (!url.pathname.includes('.') && !url.pathname.endsWith('/')) {
        const fallbackUrl = event.request.url + '.html';
        return caches.match(fallbackUrl).then(fallbackCached => {
          if (fallbackCached) return fallbackCached;
          return fetchAndCache(event.request);
        });
      }

      return fetchAndCache(event.request);
    })
  );
});

function fetchAndCache(request) {
  return fetch(request).then(response => {
    // Only cache successful same-origin responses
    if (!response || response.status !== 200 || response.type === 'error') {
      return response;
    }

    // Clean redirected responses so they can be cached safely without TypeErrors
    const responseToCache = response.redirected ? cleanResponse(response) : response.clone();
    
    caches.open(CACHE_NAME).then(cache => {
      cache.put(request, responseToCache);
    });

    return response;
  }).catch(() => {
    // Fallback if offline
    if (request.headers.get('accept') && request.headers.get('accept').includes('text/html')) {
      return caches.match('./index.html');
    }
  });
}

// Clean redirected responses by copying their contents to a new Response object
function cleanResponse(response) {
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers: response.headers
  });
}
