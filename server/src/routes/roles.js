import { Router } from 'express'
import { z } from 'zod'
import { pool } from '../db.js'
import { authenticate } from '../middleware/auth.js'
import { requirePermission } from '../middleware/permission.js'
import { audit } from '../middleware/operation-log.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { parseId } from '../utils/pagination.js'
import { parseSchema } from '../utils/validation.js'
import { toRoleRecord } from '../utils/serializers.js'
import {
  getActionPermissionCodes,
  replaceRolePermissions,
} from '../services/permission-service.js'
import { getRoleActionPermissions } from '../services/user-service.js'

const router = Router()
router.use(authenticate)

const roleStatusSchema = z.enum(['active', 'disabled'], { message: '角色状态不正确' })
const permissionCodesSchema = z.array(z.string()).default([])

const createRoleSchema = z.object({
  name: z.string().trim().min(1, '请输入角色名称').max(50, '角色名称过长'),
  code: z
    .string()
    .trim()
    .regex(/^[a-z][a-z0-9_]{2,19}$/, '标识需为 3-20 位小写字母、数字或下划线'),
  description: z.string().trim().min(1, '请填写角色说明').max(255, '角色说明过长'),
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/, '角色颜色格式不正确').optional().default('#6366f1'),
  status: roleStatusSchema.optional().default('active'),
  permissions: permissionCodesSchema.optional().default(['profile:view']),
})

const updateRoleSchema = z.object({
  name: z.string().trim().min(1, '请输入角色名称').max(50, '角色名称过长'),
  code: z.string().optional(),
  description: z.string().trim().min(1, '请填写角色说明').max(255, '角色说明过长'),
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/, '角色颜色格式不正确').optional(),
  status: roleStatusSchema.optional(),
})

const permissionsSchema = z.object({
  permissions: z.array(z.string()).default([]),
})

const ROLE_SELECT = `
  SELECT r.*,
         (SELECT COUNT(*) FROM users u WHERE u.role_id = r.id) AS member_count
    FROM roles r
`

async function fetchRole(id) {
  const [rows] = await pool.query(`${ROLE_SELECT} WHERE r.id = ? LIMIT 1`, [id])
  if (!rows[0]) return null
  const permissions = await getRoleActionPermissions(id)
  return toRoleRecord(rows[0], permissions)
}

async function validatePermissionCodes(codes) {
  const unique = [...new Set(codes)]
  const valid = await getActionPermissionCodes(unique)
  if (valid.length !== unique.length) {
    throw new HttpError(400, '包含无效的权限标识')
  }
  return unique
}

router.get(
  '/',
  requirePermission('system:role:list'),
  asyncHandler(async (req, res) => {
    const [roleRows] = await pool.query(`${ROLE_SELECT} ORDER BY r.id ASC`)
    const [permissionRows] = await pool.query(
      `SELECT rp.role_id, p.code
         FROM role_permissions rp
         JOIN permissions p ON p.id = rp.permission_id
        WHERE p.code NOT IN ('system', 'business', 'monitor', 'agent')
        ORDER BY p.sort ASC, p.id ASC`,
    )

    const permissionMap = new Map()
    for (const row of permissionRows) {
      const list = permissionMap.get(Number(row.role_id)) || []
      list.push(row.code)
      permissionMap.set(Number(row.role_id), list)
    }

    ok(
      res,
      roleRows.map((row) => toRoleRecord(row, permissionMap.get(Number(row.id)) || [])),
    )
  }),
)

// Agent 的 create_role 确认走此接口；角色与权限关联在同一数据库事务中保存。
router.post(
  '/',
  requirePermission('system:role:list'),
  audit('角色管理', '新增角色'),
  asyncHandler(async (req, res) => {
    const body = parseSchema(createRoleSchema, req.body)
    const [existing] = await pool.query('SELECT id FROM roles WHERE code = ? LIMIT 1', [body.code])
    if (existing.length) throw new HttpError(400, '角色标识已存在')

    const permissions = await validatePermissionCodes(body.permissions)
    const connection = await pool.getConnection()
    let roleId
    try {
      await connection.beginTransaction()
      const [result] = await connection.query(
        `INSERT INTO roles (name, code, description, color, status)
         VALUES (?, ?, ?, ?, ?)`,
        [body.name, body.code, body.description, body.color, body.status],
      )
      roleId = result.insertId
      await replaceRolePermissions(connection, roleId, permissions)
      await connection.commit()
    } catch (error) {
      await connection.rollback()
      throw error
    } finally {
      connection.release()
    }

    const role = await fetchRole(roleId)
    ok(res, role, '角色创建成功')
  }),
)

// Agent 的 set_role_permissions 确认走此接口，含义是替换该角色完整权限集合。
router.put(
  '/:id/permissions',
  requirePermission('system:role:list'),
  audit('角色管理', '分配权限'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '角色 ID')
    const body = parseSchema(permissionsSchema, req.body)
    const [roleRows] = await pool.query('SELECT id, code FROM roles WHERE id = ? LIMIT 1', [id])
    if (!roleRows[0]) throw new HttpError(404, '角色不存在')
    if (roleRows[0].code === 'admin') throw new HttpError(400, '超级管理员角色权限不可修改')

    const permissions = await validatePermissionCodes(body.permissions)
    const connection = await pool.getConnection()
    try {
      await connection.beginTransaction()
      await replaceRolePermissions(connection, id, permissions)
      await connection.commit()
    } catch (error) {
      await connection.rollback()
      throw error
    } finally {
      connection.release()
    }

    ok(res, null, '角色权限已保存')
  }),
)

router.put(
  '/:id',
  requirePermission('system:role:list'),
  audit('角色管理', '编辑角色'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '角色 ID')
    const body = parseSchema(updateRoleSchema, req.body)
    const [roleRows] = await pool.query('SELECT * FROM roles WHERE id = ? LIMIT 1', [id])
    if (!roleRows[0]) throw new HttpError(404, '角色不存在')

    await pool.query(
      `UPDATE roles
          SET name = ?, description = ?, color = ?, status = ?
        WHERE id = ?`,
      [
        body.name,
        body.description,
        body.color || roleRows[0].color,
        body.status || roleRows[0].status,
        id,
      ],
    )

    const role = await fetchRole(id)
    ok(res, role, '角色已更新')
  }),
)

router.delete(
  '/:id',
  requirePermission('system:role:list'),
  audit('角色管理', '删除角色'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '角色 ID')
    const [roleRows] = await pool.query('SELECT id, code FROM roles WHERE id = ? LIMIT 1', [id])
    if (!roleRows[0]) throw new HttpError(404, '角色不存在')
    if (roleRows[0].code === 'admin') throw new HttpError(400, '超级管理员角色不可删除')

    const [[{ memberCount }]] = await pool.query(
      'SELECT COUNT(*) AS memberCount FROM users WHERE role_id = ?',
      [id],
    )
    if (Number(memberCount) > 0) {
      throw new HttpError(400, '该角色下仍有成员，暂不可删除')
    }

    await pool.query('DELETE FROM roles WHERE id = ?', [id])
    ok(res, null, '角色已删除')
  }),
)

export default router
