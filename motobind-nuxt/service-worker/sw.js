import { cleanupOutdatedCaches, matchPrecache, precacheAndRoute } from 'workbox-precaching'
import { registerRoute, setCatchHandler } from 'workbox-routing'

const NAVIGATION_TIMEOUT_MS = 8_000

// Keep the generated precache manifest in sync with each Nuxt build.
// Workbox removes outdated precache revisions during activation.
precacheAndRoute(self.__WB_MANIFEST)
cleanupOutdatedCaches()

// Activate the new worker promptly so clients stop using an older worker.
// Navigation requests are never cached: SSR pages may contain user-specific data.
self.addEventListener('install', (event) => {
  event.waitUntil(self.skipWaiting())
})

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim())
})

registerRoute(
  ({ request }) => request.mode === 'navigate',
  async ({ event }) => {
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), NAVIGATION_TIMEOUT_MS)

    try {
      // Do not put HTML documents in Cache Storage. Only use the network for
      // navigations, with a bounded wait so a stalled connection cannot hang
      // the browser indefinitely.
      return await fetch(new Request(event.request, { signal: controller.signal }))
    } catch {
      const offlinePage = await matchPrecache('/offline.html')
      return offlinePage || new Response(
        'MotoBind временно недоступен. Проверьте подключение к интернету и попробуйте ещё раз.',
        {
          status: 503,
          statusText: 'Service Unavailable',
          headers: { 'Content-Type': 'text/plain; charset=utf-8' },
        },
      )
    } finally {
      clearTimeout(timeoutId)
    }
  },
)

setCatchHandler(async ({ event }) => {
  if (event.request.destination === 'document') {
    return (await matchPrecache('/offline.html')) || new Response(
      'MotoBind временно недоступен. Проверьте подключение к интернету и попробуйте ещё раз.',
      {
        status: 503,
        statusText: 'Service Unavailable',
        headers: { 'Content-Type': 'text/plain; charset=utf-8' },
      },
    )
  }

  return Response.error()
})

self.addEventListener('push', (event) => {
  let payload = {}

  try {
    payload = event.data ? event.data.json() : {}
  } catch {
    payload = { body: event.data?.text() || '' }
  }

  event.waitUntil(self.registration.showNotification(payload.title || 'MotoBind', {
    body: payload.body || payload.message || 'У вас новое уведомление',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/icon-192x192.png',
    data: { url: payload.url || payload.data?.url || '/notifications' },
  }))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()

  const destination = new URL(
    event.notification.data?.url || '/notifications',
    self.location.origin,
  )

  if (destination.origin !== self.location.origin) return

  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({
      type: 'window',
      includeUncontrolled: true,
    })
    const existing = windows.find(
      (client) => new URL(client.url).origin === self.location.origin,
    )

    if (existing) {
      await existing.navigate(destination.href)
      return existing.focus()
    }

    return self.clients.openWindow(destination.href)
  })())
})
