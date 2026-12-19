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

// Refresh tokens are rotated by Flask. Keep the result briefly so requests that
// arrived with the same old cookie reuse the same rotation instead of racing it.
const refreshRequests = new Map<string, RefreshRequest>()
const REFRESH_RESULT_TTL_MS = 10_000

function refreshTokens(
  refreshToken: string,
  baseURL: string,
  authPrefix: string,
): Promise<RefreshResult> {
  const cached = refreshRequests.get(refreshToken)
  if (cached && cached.expiresAt > Date.now()) {
    return cached.promise
  }
  if (cached) refreshRequests.delete(refreshToken)

  const promise = $fetch<RefreshResult>(
    `${baseURL}${authPrefix}/refresh`,
    { method: 'POST', body: { refresh_token: refreshToken } },
  )

  refreshRequests.set(refreshToken, {
    promise,
    expiresAt: Date.now() + REFRESH_RESULT_TTL_MS,
  })

  // Failed refreshes must not remain cached. Successful results stay available
  // for the short grace period to cover requests already in flight.
  promise.catch(() => {
    const current = refreshRequests.get(refreshToken)
    if (current?.promise === promise) refreshRequests.delete(refreshToken)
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
      // Only a definitive rejection means the session is no longer recoverable.
      // Network errors and backend 5xx responses must not destroy valid cookies.
      const status = getErrorStatus(refreshError)
      if (status === 401 || status === 422) {
        clearAuthCookies(event)
      }
      throw refreshError
    }

    setAuthCookies(event, result.access_token, result.refresh_token)
    // Keep this outside the refresh try/catch: a failed original request must
    // not be mistaken for a failed refresh and must never clear fresh cookies.
    return execute(result.access_token)
  }

  const accessToken = getAccessToken(event)

  // The access cookie may be absent while the refresh cookie is still valid.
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
