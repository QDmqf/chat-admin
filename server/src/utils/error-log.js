import { pool } from '../db.js'
import { getClientIp } from './request-meta.js'

const sensitiveKeyPattern = /password|token|secret|authorization|cookie/i

function sanitizeValue(value, depth = 0) {
  if (value == null || depth > 4) return value
  if (Array.isArray(value)) {
    return value.slice(0, 30).map((item) => sanitizeValue(item, depth + 1))
  }
  if (typeof value === 'object') {
    const output = {}
    for (const [key, item] of Object.entries(value)) {
      output[key] = sensitiveKeyPattern.test(key) ? '[REDACTED]' : sanitizeValue(item, depth + 1)
    }
    return output
  }
  if (typeof value === 'string') {
    return value.length > 1000 ? `${value.slice(0, 1000)}…` : value
  }
  return value
}

function serializeBody(body) {
  if (!body || (typeof body === 'object' && !Object.keys(body).length)) return null
  try {
    return JSON.stringify(sanitizeValue(body)).slice(0, 16000)
  } catch {
    return null
  }
}

/**
 * 记录失败的 API 请求。使用 fire-and-forget，避免日志写入失败影响原始响应。
 * 智能助手通过 /api/monitor/error-logs 只读查询这些记录。
 */
export function writeErrorLog(req, { statusCode, message, error }) {
  const body = req.body || {}
  const username = req.user?.username || body.username || ''
  const stack = error?.stack || null

  pool
    .query(
      `INSERT INTO error_logs
         (trace_id, user_id, username, method, path, status_code, business_code,
          message, error_stack, request_body, ip)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      [
        req.traceId || '',
        req.user?.id || null,
        String(username).slice(0, 50),
        req.method,
        req.originalUrl.split('?')[0],
        statusCode,
        statusCode,
        String(message || '请求失败').slice(0, 255),
        stack ? String(stack).slice(0, 32000) : null,
        serializeBody(body),
        getClientIp(req),
      ],
    )
    .catch((logError) => {
      console.error('[error-log] write failed:', logError.message)
    })
}
