export default defineNuxtRouteMiddleware(async () => {
  const auth = useAuthStore()

  if (auth.status === 'idle' || auth.status === 'loading') {
    await auth.fetchUser()
  }

  if (auth.isAuthenticated) {
    return navigateTo('/garage')
  }
})
