import { pool } from '../db.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'

export function requirePermission(permission) {
  return asyncHandler(async (req, res, next) => {
    if (req.user?.roleCode === 'admin') return next()

    const [rows] = await pool.query(
      `SELECT 1
         FROM permissions p
         JOIN role_permissions rp ON rp.permission_id = p.id
        WHERE rp.role_id = ? AND p.code = ?
        LIMIT 1`,
      [req.user.roleId, permission],
    )

    if (!rows.length) {
      throw new HttpError(403, '当前账号没有操作权限')
    }
    next()
  })
}
