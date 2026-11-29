import { pool } from '../db.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'

// 工具在 Python 中检查权限后，业务接口仍查数据库复核；角色授权变化可在后续请求生效。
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
