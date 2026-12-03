import { proxyRequest } from 'h3'
import { getAccessToken } from '../../../../../../../utils/auth'

export default defineEventHandler(async (event) => {
  const token = getAccessToken(event)
  if (!token) {
    throw createError({ statusCode: 401, statusMessage: 'Unauthorized' })
  }

  const config = useRuntimeConfig(event)
  const recordId = getRouterParam(event, 'recordId')
  const attachmentId = getRouterParam(event, 'attachmentId')
  if (!recordId || !attachmentId) {
    throw createError({ statusCode: 400, statusMessage: 'Invalid attachment path' })
  }

  const target = `${String(config.flaskApiBase).replace(/\\/$/, '')}/api/v2/maintenance-records/${recordId}/attachments/${attachmentId}/file`
  return proxyRequest(event, target, {
    headers: { Authorization: `Bearer ${token}` },
  })
})
