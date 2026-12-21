import { forwardApiError } from '../../utils/forwardApiError'

export default defineEventHandler(async (event) => {
  const body = await readBody<{ email?: string }>(event)
  const config = useRuntimeConfig(event)

  if (!body?.email || typeof body.email !== 'string') {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'Email обязателен',
    })
  }

  try {
    return await $fetch(
      `${config.flaskApiBase}${config.flaskAuthPrefix}/forgot-password`,
      {
        method: 'POST',
        body: { email: body.email },
      },
    )
  } catch (error) {
    forwardApiError(error)
  }
})
