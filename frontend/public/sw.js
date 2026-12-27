const CACHE_NAME = 'fincura-v2'
const STATIC_CACHE = 'fincura-static-v2'

// Static assets to pre-cache
const PRECACHE_URLS = [
  '/',
  '/index.html',
]

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE).then((cache) => cache.addAll(PRECACHE_URLS))
  )
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((k) => k !== CACHE_NAME && k !== STATIC_CACHE)
          .map((k) => caches.delete(k))
      )
    )
  )
  self.clients.claim()
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)

  // Network-first for API calls — never cache auth or data endpoints
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(fetch(request))
    return
  }

  // Cache-first for static assets (JS, CSS, fonts, images)
  if (
    request.destination === 'script' ||
    request.destination === 'style' ||
    request.destination === 'font' ||
    request.destination === 'image'
  ) {
    event.respondWith(
      caches.match(request).then(
        (cached) =>
          cached ??
          fetch(request).then((res) => {
            // Never keep an error page in place of a file
            if (!res.ok) return res
            const clone = res.clone()
            caches.open(CACHE_NAME).then((cache) => cache.put(request, clone))
            return res
          })
      )
    )
    return
  }

  // Network-first with offline fallback for navigation
  event.respondWith(
    fetch(request).then((res) => {
      // Keep the offline copy in step with the files it points to
      if (res.ok && request.mode === 'navigate') {
        const clone = res.clone()
        event.waitUntil(caches.open(STATIC_CACHE).then((cache) => cache.put('/index.html', clone)))
      }
      return res
    }).catch(() => caches.match('/index.html').then((r) => r ?? fetch(request)))
  )
})
