import { defineStore } from 'pinia'
import type { LoginPayload, User } from '~/types'

type AuthStatus = 'idle' | 'loading' | 'authenticated' | 'guest' | 'unavailable'

export const useAuthStore = defineStore('auth', () => {
  const api = useApi()

  const user = useState<User | null>('auth:user', () => null)
  const status = useState<AuthStatus>('auth:status', () => 'idle')
  const pending = useState<Promise<User | null> | null>('auth:pending', () => null)
  const lastFetchAttemptAt = useState<number>('auth:lastFetchAttemptAt', () => 0)
  const retryDelayMs = 15_000

  const isAuthenticated = computed(() => status.value === 'authenticated' && !!user.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isBusiness = computed(() => !!user.value?.has_business_account)

  async function fetchUser(force = false): Promise<User | null> {
    if (!force && status.value === 'authenticated') return user.value
    if (!force && status.value === 'guest') return null
    if (!force && status.value === 'unavailable' && Date.now() - lastFetchAttemptAt.value < retryDelayMs) return user.value
    if (pending.value) return pending.value

    lastFetchAttemptAt.value = Date.now()

    // Keep an already confirmed session active while it is being revalidated.
    // Only show the initial loading state when we have no known user yet.
    if (!user.value) status.value = 'loading'

    let resolve!: (v: User | null) => void
    const p = new Promise<User | null>((r) => { resolve = r })
    pending.value = p

    ;(async () => {
      try {
        const me = await api.auth.me()
        user.value = me
        status.value = 'authenticated'
        resolve(me)
      } catch (e: any) {
        const httpStatus = Number(e?.status ?? e?.statusCode ?? 0)

        if (httpStatus === 401) {
          // Only an explicit Unauthorized response proves that the session
          // is no longer valid. Network errors and server failures do not.
          user.value = null
          status.value = 'guest'
          resolve(null)
        } else {
          // 429, 5xx, network errors and unexpected responses are temporary
          // availability failures. Preserve any previously confirmed user.
          status.value = user.value ? 'authenticated' : 'unavailable'
          resolve(user.value)
        }
      } finally {
        pending.value = null
      }
    })()

    return p
  }

  async function login(payload: LoginPayload): Promise<User> {
    status.value = 'loading'
    try {
      const res = await api.auth.login(payload)
      user.value = res.user
      status.value = 'authenticated'
      return res.user
    } catch (e) {
      user.value = null
      status.value = 'guest'
      throw e
    }
  }

  async function register(payload: RegisterPayload): Promise<User> {
    status.value = 'loading'
    try {
      const res = await api.auth.register(payload)
      user.value = res.user
      status.value = 'authenticated'
      return res.user
    } catch (e) {
      user.value = null
      status.value = 'guest'
      throw e
    }
  }

  async function logout() {
    try {
      await api.auth.logout()
    } catch {
      // ignore
    } finally {
      user.value = null
      status.value = 'guest'
    }
  }

  return {
    user,
    status,
    isAuthenticated,
    isAdmin,
    isBusiness,
    fetchUser,
    login,
    register,
    logout,
  }
})
