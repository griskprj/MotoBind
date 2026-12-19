import type { H3Event } from 'h3'
import { getAccessToken, getRefreshToken, setAuthCookies, clearAuthCookies } from './auth'

interface BackendOptions {
  method?: string
  query?: Record<string, any>
  body?: unknown
  headers?: Record<string, string>
  skipAuth?: boolean
}

interface RefreshResult {
  access_token: string
  refresh_token: string
}

interface RefreshRequest {
  promise: Promise<RefreshResult>
  expiresAt: number
}

// Flask rotates refresh tokens. Requests that arrived with the same old cookie
// share one rotation result, including requests that arrive just after it settles.
const refreshRequests = new Map<string, RefreshRequest>()
const REFRESH_RESULT_TTL_MS = 10_000

function refreshTokens(
  refreshToken: string,
  baseURL: string,
  authPrefix: string,
): Promise<RefreshResult> {
  const now = Date.now()

  for (const [token, request] of refreshRequests) {
    if (request.expiresAt <= now) refreshRequests.delete(token)
  }

  const cached = refreshRequests.get(refreshToken)
  if (cached) return cached.promise

  const promise = $fetch<RefreshResult>(
    `${baseURL}${authPrefix}/refresh`,
    { method: 'POST', body: { refresh_token: refreshToken } },
  )

  const entry: RefreshRequest = {
    promise,
    expiresAt: now + REFRESH_RESULT_TTL_MS,
  }
  refreshRequests.set(refreshToken, entry)

  // Failed refreshes are never cached. Keep successful results for a short
  // grace period so already-in-flight requests can reuse the rotated tokens.
  promise.then(() => {
    if (refreshRequests.get(refreshToken) === entry) {
      entry.expiresAt = Date.now() + REFRESH_RESULT_TTL_MS
    }
  }).catch(() => {
    if (refreshRequests.get(refreshToken) === entry) {
      refreshRequests.delete(refreshToken)
    }
  })

  return promise
}

function getErrorStatus(error: any): number | undefined {
  return error?.statusCode ?? error?.status ?? error?.response?.status
}

export async function backendRequest<T>(
  event: H3Event,
  path: string,
  options: BackendOptions = {},
): Promise<T> {
  const config = useRuntimeConfig(event)
  const baseURL = config.flaskApiBase
  const { skipAuth = false, ...fetchOptions } = options

  const execute = (token?: string) => $fetch<T>(path, {
    baseURL,
    ...fetchOptions,
    headers: {
      ...fetchOptions.headers,
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })

  if (skipAuth) {
    return execute(getAccessToken(event))
  }

  const renewAndExecute = async (): Promise<T> => {
    const refreshToken = getRefreshToken(event)
    if (!refreshToken) {
      throw createError({ statusCode: 401, statusMessage: 'Unauthorized' })
    }

    let result: RefreshResult
    try {
      result = await refreshTokens(
        refreshToken,
        baseURL,
        String(config.flaskAuthPrefix),
      )
    } catch (refreshError) {
      // Only a definitive rejection invalidates the session. Network errors
      // and backend 5xx responses must not destroy otherwise valid cookies.
      const status = getErrorStatus(refreshError)
      if (status === 401 || status === 422) {
        clearAuthCookies(event)
      }
      throw refreshError
    }

    setAuthCookies(event, result.access_token, result.refresh_token)
    // Keep the original request retry outside the refresh catch: its failure
    // must not be mistaken for a failed refresh or clear newly issued cookies.
    return execute(result.access_token)
  }

  const accessToken = getAccessToken(event)

  // The access cookie may be missing while the refresh cookie is still valid.
  if (!accessToken) {
    return renewAndExecute()
  }

  try {
    return await execute(accessToken)
  } catch (error) {
    if (getErrorStatus(error) === 401) {
      return renewAndExecute()
    }
    throw error
  }
}
