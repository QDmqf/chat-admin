import { Router } from 'express'
import bcrypt from 'bcryptjs'
import { z } from 'zod'
import { config } from '../config.js'
import { pool } from '../db.js'
import { authenticate } from '../middleware/auth.js'
import { requirePermission } from '../middleware/permission.js'
import { audit } from '../middleware/operation-log.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { parseId, parsePagination, pageResult } from '../utils/pagination.js'
import { parseSchema } from '../utils/validation.js'
import { toUserRecord } from '../utils/serializers.js'

const router = Router()
router.use(authenticate)

const USER_SELECT = `
  SELECT u.id, u.name, u.username, u.email, u.phone, u.department, u.status,
         u.avatar_color, u.bio, u.location, u.last_login_at, u.created_at,
         r.code AS role_code, r.name AS role_name
    FROM users u
    JOIN roles r ON r.id = u.role_id
`

const userStatusSchema = z.enum(['active', 'disabled'], {
  message: '账号状态不正确',
})

const userFormSchema = z.object({
  name: z.string().trim().min(1, '请输入用户姓名').max(50, '用户姓名过长'),
  username: z
    .string()
    .trim()
    .regex(/^[a-zA-Z][a-zA-Z0-9._]{2,19}$/, '账号需以字母开头，3-20 位字母、数字或 . _'),
  email: z.string().trim().email('邮箱格式不正确').max(120, '邮箱过长'),
  phone: z.string().regex(/^1[3-9]\d{9}$/, '手机号格式不正确'),
  department: z.string().trim().min(1, '请选择所属部门').max(64, '部门名称过长'),
  roleCode: z.string().trim().min(1, '请选择用户角色'),
  status: userStatusSchema.default('active'),
})

const batchDeleteSchema = z.object({
  ids: z
    .array(z.number().int().positive())
    .min(1, '请选择需要删除的用户')
    .transform((ids) => [...new Set(ids)]),
})

const DEFAULT_PASSWORD_HASH = bcrypt.hashSync(config.defaultPassword, 10)

async function getUserRecord(id) {
  const [rows] = await pool.query(`${USER_SELECT} WHERE u.id = ? LIMIT 1`, [id])
  return rows[0] || null
}

async function getRoleByCode(roleCode) {
  const [rows] = await pool.query(
    'SELECT id, name, code, status FROM roles WHERE code = ? LIMIT 1',
    [roleCode],
  )
  return rows[0] || null
}

router.get(
  '/',
  requirePermission('system:user:list'),
  asyncHandler(async (req, res) => {
    const { page, pageSize, offset } = parsePagination(req.query)
    const keyword = String(req.query.keyword || '').trim()
    const status = String(req.query.status || '').trim()
    const roleCode = String(req.query.roleCode || '').trim()
    const department = String(req.query.department || '').trim()

    const conditions = []
    const params = []

    if (keyword) {
      const like = `%${keyword}%`
      conditions.push(
        '(u.name LIKE ? OR u.username LIKE ? OR u.email LIKE ? OR u.phone LIKE ? OR u.department LIKE ? OR r.name LIKE ?)',
      )
      params.push(like, like, like, like, like, like)
    }
    if (status) {
      if (!['active', 'disabled'].includes(status)) {
        throw new HttpError(400, '账号状态不正确')
      }
      conditions.push('u.status = ?')
      params.push(status)
    }
    if (roleCode) {
      conditions.push('r.code = ?')
      params.push(roleCode)
    }
    if (department) {
      conditions.push('u.department = ?')
      params.push(department)
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : ''
    const [countRows] = await pool.query(
      `SELECT COUNT(*) AS total FROM users u JOIN roles r ON r.id = u.role_id ${where}`,
      params,
    )
    const [rows] = await pool.query(
      `${USER_SELECT} ${where} ORDER BY u.id DESC LIMIT ? OFFSET ?`,
      [...params, pageSize, offset],
    )

    ok(res, pageResult(rows.map(toUserRecord), countRows[0].total, page, pageSize))
  }),
)

router.get(
  '/:id',
  requirePermission('system:user:list'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '用户 ID')
    const user = await getUserRecord(id)
    if (!user) throw new HttpError(404, '用户不存在')
    ok(res, toUserRecord(user))
  }),
)

router.post(
  '/',
  requirePermission('system:user:add'),
  audit('用户管理', '新增用户'),
  asyncHandler(async (req, res) => {
    const body = parseSchema(userFormSchema, req.body)
    const role = await getRoleByCode(body.roleCode)
    if (!role) throw new HttpError(400, '所选角色不存在')

    const [existing] = await pool.query('SELECT id FROM users WHERE username = ? LIMIT 1', [
      body.username,
    ])
    if (existing.length) throw new HttpError(400, '该登录账号已存在，请更换')

    const avatarColor =
      config.avatarColors[Math.floor(Math.random() * config.avatarColors.length)]
    const [result] = await pool.query(
      `INSERT INTO users
         (name, username, password_hash, email, phone, department, role_id, status, avatar_color)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      [
        body.name,
        body.username,
        DEFAULT_PASSWORD_HASH,
        body.email,
        body.phone,
        body.department,
        role.id,
        body.status,
        avatarColor,
      ],
    )

    const user = await getUserRecord(result.insertId)
    ok(res, toUserRecord(user), '用户创建成功')
  }),
)

router.post(
  '/batch-delete',
  requirePermission('system:user:delete'),
  audit('用户管理', '批量删除用户'),
  asyncHandler(async (req, res) => {
    const { ids } = parseSchema(batchDeleteSchema, req.body)
    if (ids.includes(1)) throw new HttpError(400, '系统超级管理员不可删除')
    if (ids.includes(req.user.id)) throw new HttpError(400, '不能删除当前登录账号')

    const placeholders = ids.map(() => '?').join(', ')
    const [result] = await pool.query(`DELETE FROM users WHERE id IN (${placeholders})`, ids)
    ok(res, { count: result.affectedRows }, `已删除 ${result.affectedRows} 个用户`)
  }),
)

router.post(
  '/:id/reset-password',
  requirePermission('system:user:edit'),
  audit('用户管理', '重置密码'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '用户 ID')
    const user = await getUserRecord(id)
    if (!user) throw new HttpError(404, '用户不存在')

    await pool.query('UPDATE users SET password_hash = ? WHERE id = ?', [DEFAULT_PASSWORD_HASH, id])
    ok(res, null, '密码已重置为 Chat@123456')
  }),
)

router.put(
  '/:id',
  requirePermission('system:user:edit'),
  audit('用户管理', '编辑用户'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '用户 ID')
    const body = parseSchema(userFormSchema, req.body)
    const user = await getUserRecord(id)
    if (!user) throw new HttpError(404, '用户不存在')

    const role = await getRoleByCode(body.roleCode)
    if (!role) throw new HttpError(400, '所选角色不存在')

    const [conflict] = await pool.query(
      'SELECT id FROM users WHERE username = ? AND id <> ? LIMIT 1',
      [body.username, id],
    )
    if (conflict.length) throw new HttpError(400, '该登录账号已存在，请更换')

    await pool.query(
      `UPDATE users
          SET name = ?, username = ?, email = ?, phone = ?, department = ?,
              role_id = ?, status = ?
        WHERE id = ?`,
      [
        body.name,
        body.username,
        body.email,
        body.phone,
        body.department,
        role.id,
        body.status,
        id,
      ],
    )

    const updated = await getUserRecord(id)
    ok(res, toUserRecord(updated), '用户信息已更新')
  }),
)

router.delete(
  '/:id',
  requirePermission('system:user:delete'),
  audit('用户管理', '删除用户'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '用户 ID')
    if (id === 1) throw new HttpError(400, '系统超级管理员不可删除')
    if (id === req.user.id) throw new HttpError(400, '不能删除当前登录账号')

    const [result] = await pool.query('DELETE FROM users WHERE id = ?', [id])
    if (!result.affectedRows) throw new HttpError(404, '用户不存在')
    ok(res, null, '用户已删除')
  }),
)

export default router
