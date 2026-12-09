export default defineNuxtRouteMiddleware(async (to) => {
  // Do not call /auth/me during SSR: every independent Nuxt SSR request gets
  // a fresh Pinia/nuxt state and would repeat the same session lookup.
  // The client middleware performs the check once after hydration.
  if (import.meta.server) return

  const auth = useAuthStore()

  if (auth.status === 'idle' || auth.status === 'loading') {
    await auth.fetchUser()
  }

  // A 429 from /auth/me is a temporary rate limit, not a confirmed guest session.
  if (auth.status !== 'unavailable' && !auth.isAuthenticated) {
    return navigateTo({
      path: '/login',
      query: { redirect: to.fullPath },
    })
  }
})