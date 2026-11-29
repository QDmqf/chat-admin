import { pool } from '../db.js'
import { getClientIp } from '../utils/request-meta.js'

export function audit(module, action) {
  return (req, res, next) => {
    const startedAt = Date.now()

    // 包含 Agent 触发的业务操作；响应完成后异步写审计，不与业务事务一同提交。
    res.on('finish', () => {
      if (!req.user) return
      const success = res.statusCode >= 200 && res.statusCode < 400
      const duration = Date.now() - startedAt

      pool
        .query(
          `INSERT INTO operation_logs
             (operator_user_id, operator, module, action, method, path, ip, duration,
              status, message, trace_id, error_stack)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
          [
            req.user.id,
            req.user.name,
            module,
            action,
            req.method,
            req.originalUrl.split('?')[0],
            getClientIp(req),
            duration,
            success ? 'success' : 'failed',
            success ? '' : res.locals.errorMessage || '操作失败',
            req.traceId || '',
            success ? null : res.locals.errorStack || null,
          ],
        )
        .catch((error) => {
          console.error('[operation-log] write failed:', error.message)
        })
    })

    next()
  }
}
