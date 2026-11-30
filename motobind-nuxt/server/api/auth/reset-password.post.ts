import { forwardApiError } from '../../utils/forwardApiError'

export default defineEventHandler(async (event) => {
  const body = await readBody<{ token?: string; new_password?: string }>(event)
  const config = useRuntimeConfig(event)

  if (!body?.token || !body?.new_password) {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'Токен и новый пароль обязательны',
    })
  }

  try {
    return await $fetch(
      `${config.flaskApiBase}${config.flaskAuthPrefix}/reset-password`,
      {
        method: 'POST',
        body: {
          token: body.token,
          new_password: body.new_password,
        },
      },
    )
  } catch (error) {
    forwardApiError(error)
  }
})
