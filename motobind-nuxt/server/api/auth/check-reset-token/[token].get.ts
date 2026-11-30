import { forwardApiError } from '../../../../utils/forwardApiError'

export default defineEventHandler(async (event) => {
  const token = getRouterParam(event, 'token')
  const config = useRuntimeConfig(event)

  if (!token) {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'Токен обязателен',
    })
  }

  try {
    return await $fetch(
      `${config.flaskApiBase}${config.flaskAuthPrefix}/check-reset-token/${encodeURIComponent(token)}`,
    )
  } catch (error) {
    forwardApiError(error)
  }
})
