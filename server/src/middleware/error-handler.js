import { ZodError } from 'zod'
import { HttpError } from '../utils/http-error.js'
import { writeErrorLog } from '../utils/error-log.js'

export function notFoundHandler(req, res) {
  res.status(404).json({ code: 404, message: '请求的资源不存在', data: null })
}

export function errorHandler(error, req, res, next) {
  if (res.headersSent) return next(error)

  let status = 500
  let message = '服务器内部错误'

  if (error instanceof HttpError) {
    status = error.status
    message = error.message
  } else if (error instanceof ZodError) {
    status = 400
    message = error.issues[0]?.message || '请求参数不正确'
  } else if (error?.type === 'entity.parse.failed') {
    status = 400
    message = '请求 JSON 格式不正确'
  } else if (error?.code === 'ER_DUP_ENTRY') {
    status = 400
    message = '数据已存在，请检查唯一字段'
  } else {
    console.error('[api-error]', req.method, req.originalUrl, error)
  }

  res.locals.errorMessage = message
  res.locals.errorStack = error?.stack || ''
  writeErrorLog(req, { statusCode: status, message, error })
  res.status(status).json({ code: status, message, data: null })
}
