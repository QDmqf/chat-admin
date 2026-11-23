import { Router } from 'express'
import { pool } from '../db.js'
import { authenticate } from '../middleware/auth.js'
import { requirePermission } from '../middleware/permission.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { parsePagination, pageResult } from '../utils/pagination.js'
import { toLoginLogRecord, toOperationLogRecord } from '../utils/serializers.js'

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

    if (status && !['success', 'failed'].includes(status)) {
      throw new HttpError(400, '操作状态不正确')
    }

    const conditions = []
    const params = []
    if (keyword) {
      const like = `%${keyword}%`
      conditions.push('(operator LIKE ? OR module LIKE ? OR action LIKE ? OR path LIKE ? OR ip LIKE ?)')
      params.push(like, like, like, like, like)
    }
    if (status) {
      conditions.push('status = ?')
      params.push(status)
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

export default router
