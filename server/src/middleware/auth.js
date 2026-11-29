import jwt from 'jsonwebtoken'
import { pool } from '../db.js'
import { config } from '../config.js'
import { HttpError } from '../utils/http-error.js'

// Agent 转发的也是普通用户 JWT；每次重新读取账号状态，不能借助手绕过停用检查。
export async function authenticate(req, res, next) {
  const header = req.headers.authorization || ''
  const token = header.startsWith('Bearer ') ? header.slice(7).trim() : ''

  if (!token) {
    return next(new HttpError(401, '请先登录'))
  }

  try {
    const payload = jwt.verify(token, config.jwt.secret)
    const [rows] = await pool.query(
      `SELECT u.id, u.name, u.username, u.status,
              u.role_id AS roleId, r.code AS roleCode, r.name AS roleName
         FROM users u
         JOIN roles r ON r.id = u.role_id
        WHERE u.id = ?
        LIMIT 1`,
      [payload.sub],
    )

    const user = rows[0]
    if (!user) return next(new HttpError(401, '登录状态已失效，请重新登录'))
    if (user.status !== 'active') return next(new HttpError(401, '账号已被停用，请重新登录'))

    req.user = user
    next()
  } catch {
    next(new HttpError(401, '登录状态已过期，请重新登录'))
  }
}
