/**
 * Prevent browsers and intermediary caches from reusing an old SSR document
 * after a deployment. Nuxt asset filenames are content-hashed and immutable;
 * HTML must always be fetched fresh so it references the matching build.
 */
export default defineEventHandler((event) => {
  if (event.method !== 'GET' && event.method !== 'HEAD') return

  const accept = getRequestHeader(event, 'accept') || ''
  if (!accept.includes('text/html')) return

  const pathname = getRequestURL(event).pathname
  if (pathname.startsWith('/api/')) return

  setResponseHeaders(event, {
    'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
    'Pragma': 'no-cache',
    'Expires': '0',
  })
})
