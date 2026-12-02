import { backendRequest } from '../../utils/backend'

export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig(event)
  const routePath = getRouterParam(event, 'path')

  if (!routePath || routePath.includes('..')) {
    throw createError({ statusCode: 400, statusMessage: 'Invalid API path' })
  }

  const apiPrefix = String(config.flaskApiPrefix || '/api').replace(/^\/+|\/+$/g, '')
  const path = `/${apiPrefix}/${routePath}`
  const method = getMethod(event)
  const isRobokassaCallback = routePath === 'payments/robokassa/result'
  const isPublicSeoContent = [
    'manual/list',
    'learning/courses',
    'learning/articles',
  ].includes(routePath) || /^manual\/\d+$/.test(routePath) || /^learning\/courses\/[^/]+$/.test(routePath) || /^learning\/articles\/[^/]+$/.test(routePath)

  let body: unknown
  if (!['GET', 'HEAD'].includes(method)) {
    const contentType = getHeader(event, 'content-type') || ''
    if (isRobokassaCallback || contentType.includes('multipart/form-data')) {
      body = await readRawBody(event, false)
    } else {
      body = await readBody(event)
    }
  }

  try {
    return await backendRequest(event, path, {
      method,
      query: getQuery(event),
      body,
      ...((isRobokassaCallback || isPublicSeoContent || routePath === 'user/unsubscribe') ? { skipAuth: true } : {}),
      headers: {
        ...(getHeader(event, 'content-type')
          ? { 'Content-Type': getHeader(event, 'content-type')! }
          : {})
      }
    })
  } catch (error: any) {
    // Preserve the Flask validation response for the unsubscribe page.
    if (routePath === 'user/unsubscribe') {
      const statusCode = error.statusCode ?? error.response?.status ?? 500
      const data = error.data ?? error.response?._data ?? {}
      const message = data.error ?? data.message ?? error.message ?? 'Не удалось выполнить запрос'

      throw createError({
        statusCode,
        statusMessage: message,
        message,
        data,
      })
    }

    throw error
  }
})
