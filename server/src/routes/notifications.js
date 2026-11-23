import { Router } from 'express'
import { pool } from '../db.js'
import { authenticate } from '../middleware/auth.js'
import { asyncHandler } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { toNotificationRecord } from '../utils/serializers.js'

const router = Router()
router.use(authenticate)

router.get(
  '/',
  asyncHandler(async (req, res) => {
    const [rows] = await pool.query(
      `SELECT id, title, description, type, is_read, created_at
         FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC`,
      [req.user.id],
    )
    ok(res, rows.map(toNotificationRecord))
  }),
)

router.put(
  '/read-all',
  asyncHandler(async (req, res) => {
    await pool.query(
      'UPDATE notifications SET is_read = 1, read_at = NOW() WHERE user_id = ? AND is_read = 0',
      [req.user.id],
    )
    ok(res, null, '已全部标记为已读')
  }),
)

export default router
