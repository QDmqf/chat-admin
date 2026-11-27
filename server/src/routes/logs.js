import { Router } from 'express'
import { pool } from '../db.js'
import { authenticate } from '../middleware/auth.js'
import { requirePermission } from '../middleware/permission.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { parsePagination, pageResult } from '../utils/pagination.js'
import { toErrorLogRecord, toLoginLogRecord, toOperationLogRecord } from '../utils/serializers.js'

const router = Router()
router.use(authenticate)

router.get(
  '/login-logs',
  requirePermission('monitor:log:list'),
  asyncHandler(async (req, res) => {
    const { page, pageSize, offset } = parsePagination(req.query)
    const keyword = String(req.query.keyword || '').trim()
    const status = String(req.query.status || '').trim()

    if (status && !['success', 'failed'].includes(status)) {
      throw new HttpError(400, '登录状态不正确')
    }

    const conditions = []
    const params = []
    if (keyword) {
      const like = `%${keyword}%`
      conditions.push('(username LIKE ? OR ip LIKE ? OR location LIKE ? OR browser LIKE ? OR os LIKE ?)')
      params.push(like, like, like, like, like)
    }
    if (status) {
      conditions.push('status = ?')
      params.push(status)
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : ''
    const [countRows] = await pool.query(
      `SELECT COUNT(*) AS total FROM login_logs ${where}`,
      params,
    )
    const [rows] = await pool.query(
      `SELECT * FROM login_logs ${where} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?`,
      [...params, pageSize, offset],
    )

    ok(res, pageResult(rows.map(toLoginLogRecord), countRows[0].total, page, pageSize))
  }),
)

router.get(
  '/operation-logs',
  requirePermission('monitor:log:list'),
  asyncHandler(async (req, res) => {
    const { page, pageSize, offset } = parsePagination(req.query)
    const keyword = String(req.query.keyword || '').trim()
    const status = String(req.query.status || '').trim()
    const traceId = String(req.query.traceId || '').trim()
    const userId = String(req.query.userId || '').trim()

    if (status && !['success', 'failed'].includes(status)) {
      throw new HttpError(400, '操作状态不正确')
    }
    if (userId && (!/^\d+$/.test(userId) || Number(userId) <= 0)) {
      throw new HttpError(400, '用户 ID 格式不正确')
    }

    const conditions = []
    const params = []
    if (keyword) {
      const like = `%${keyword}%`
      conditions.push(
        '(operator LIKE ? OR module LIKE ? OR action LIKE ? OR path LIKE ? OR ip LIKE ? OR trace_id LIKE ? OR message LIKE ?)',
      )
      params.push(like, like, like, like, like, like, like)
    }
    if (status) {
      conditions.push('status = ?')
      params.push(status)
    }
    if (traceId) {
      conditions.push('trace_id = ?')
      params.push(traceId)
    }
    if (userId) {
      conditions.push('operator_user_id = ?')
      params.push(Number(userId))
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : ''
    const [countRows] = await pool.query(
      `SELECT COUNT(*) AS total FROM operation_logs ${where}`,
      params,
    )
    const [rows] = await pool.query(
      `SELECT * FROM operation_logs ${where} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?`,
      [...params, pageSize, offset],
    )

    ok(res, pageResult(rows.map(toOperationLogRecord), countRows[0].total, page, pageSize))
  }),
)

router.get(
  '/error-logs',
  requirePermission('monitor:log:list'),
  asyncHandler(async (req, res) => {
    const { page, pageSize, offset } = parsePagination(req.query)
    const keyword = String(req.query.keyword || '').trim()
    const traceId = String(req.query.traceId || '').trim()
    const userId = String(req.query.userId || '').trim()
    const statusCode = String(req.query.statusCode || '').trim()

    if (userId && (!/^\d+$/.test(userId) || Number(userId) <= 0)) {
      throw new HttpError(400, '用户 ID 格式不正确')
    }
    if (statusCode && (!/^\d{3}$/.test(statusCode) || Number(statusCode) < 400)) {
      throw new HttpError(400, '状态码不正确')
    }

    const conditions = []
    const params = []
    if (keyword) {
      const like = `%${keyword}%`
      conditions.push(
        '(username LIKE ? OR path LIKE ? OR message LIKE ? OR error_stack LIKE ? OR trace_id LIKE ?)',
      )
      params.push(like, like, like, like, like)
    }
    if (traceId) {
      conditions.push('trace_id = ?')
      params.push(traceId)
    }
    if (userId) {
      conditions.push('user_id = ?')
      params.push(Number(userId))
    }
    if (statusCode) {
      conditions.push('status_code = ?')
      params.push(Number(statusCode))
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : ''
    const [countRows] = await pool.query(
      `SELECT COUNT(*) AS total FROM error_logs ${where}`,
      params,
    )
    const [rows] = await pool.query(
      `SELECT * FROM error_logs ${where} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?`,
      [...params, pageSize, offset],
    )

    ok(res, pageResult(rows.map(toErrorLogRecord), countRows[0].total, page, pageSize))
  }),
)

export default router
