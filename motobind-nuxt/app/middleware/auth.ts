export default defineNuxtRouteMiddleware(async (to) => {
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
