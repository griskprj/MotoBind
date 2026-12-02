import { backendRequest } from '../../utils/backend'

export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig(event)
  const routePath = getRouterParam(event, 'path')

  if (!routePath || routePath.includes('..')) {
    throw createError({ statusCode: 400, statusMessage: 'Invalid API path' })
  }

  const apiPrefix = String(config.flaskApiPrefix || '/api').replace(/^\/+|\/+$/g, '')
  let path = `/${apiPrefix}/${routePath}`
  // Nuxt's catch-all route parameter drops the trailing slash. Restore it for
  // Flask collection endpoints that are registered with a trailing slash,
  // otherwise Flask answers with an unnecessary 308 redirect.
  if (
    /^motorcycle\\/\\d+\\/components$/.test(routePath) ||
    routePath === 'v2/maintenance-templates'
  ) {
    path += '/'
  }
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

  return backendRequest(event, path, {
    method,
    query: getQuery(event),
    body,
    ...((isRobokassaCallback || isPublicSeoContent) ? { skipAuth: true } : {}),
    headers: {
      ...(getHeader(event, 'content-type')
        ? { 'Content-Type': getHeader(event, 'content-type')! }
        : {})
    }
  })
})
