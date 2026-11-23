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
import { buildMenuTree, toMenuRecord } from '../utils/serializers.js'

const router = Router()
router.use(authenticate)

const menuBaseSchema = z.object({
  parentId: z.coerce.number().int().nonnegative().default(0),
  title: z.string().trim().min(1, '请输入菜单名称').max(64, '菜单名称过长'),
  name: z
    .string()
    .trim()
    .min(1, '请输入路由名称')
    .max(64, '路由名称过长')
    .regex(/^[A-Za-z][A-Za-z0-9_]*$/, '路由名称只能包含字母、数字和下划线'),
  path: z.string().trim().max(255, '路由地址过长').optional().default(''),
  icon: z.string().trim().max(64).optional().default('menu'),
  type: z.enum(['directory', 'menu', 'button'], { message: '菜单类型不正确' }),
  permission: z.string().trim().max(64).optional().default(''),
  sort: z.coerce.number().int().min(1, '排序必须大于 0').optional().default(1),
  status: z.enum(['active', 'disabled'], { message: '菜单状态不正确' }).optional().default('active'),
})

const menuSchema = menuBaseSchema.superRefine((value, ctx) => {
  if (value.type !== 'button' && !value.path) {
    ctx.addIssue({ code: 'custom', message: '页面和目录必须填写路由地址', path: ['path'] })
  }
})

async function getMenuById(id) {
  const [rows] = await pool.query('SELECT * FROM menus WHERE id = ? LIMIT 1', [id])
  return rows[0] || null
}

async function validateParent(parentId, selfId = null) {
  if (!parentId) return
  if (selfId && parentId === selfId) {
    throw new HttpError(400, '上级菜单不能设置为自身')
  }

  const parent = await getMenuById(parentId)
  if (!parent) throw new HttpError(400, '上级菜单不存在')
  if (parent.type !== 'directory') throw new HttpError(400, '上级菜单必须是目录类型')

  if (selfId) {
    const [rows] = await pool.query(
      `WITH RECURSIVE descendants AS (
         SELECT id FROM menus WHERE parent_id = ?
         UNION ALL
         SELECT m.id FROM menus m JOIN descendants d ON m.parent_id = d.id
       )
       SELECT id FROM descendants WHERE id = ? LIMIT 1`,
      [selfId, parentId],
    )
    if (rows.length) throw new HttpError(400, '上级菜单不能设置为当前菜单的下级')
  }
}

router.get(
  '/',
  requirePermission('system:menu:list'),
  asyncHandler(async (req, res) => {
    const [rows] = await pool.query('SELECT * FROM menus ORDER BY sort ASC, id ASC')
    ok(res, buildMenuTree(rows))
  }),
)

router.post(
  '/',
  requirePermission('system:menu:list'),
  audit('菜单管理', '新增菜单'),
  asyncHandler(async (req, res) => {
    const body = parseSchema(menuSchema, req.body)
    await validateParent(body.parentId)

    const [existing] = await pool.query('SELECT id FROM menus WHERE name = ? LIMIT 1', [body.name])
    if (existing.length) throw new HttpError(400, '路由名称已存在，请更换')

    const [result] = await pool.query(
      `INSERT INTO menus
         (parent_id, title, name, path, icon, type, permission, sort, status)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      [
        body.parentId || null,
        body.title,
        body.name,
        body.path || '',
        body.icon,
        body.type,
        body.permission || '',
        body.sort,
        body.status,
      ],
    )

    const menu = await getMenuById(result.insertId)
    ok(res, toMenuRecord(menu), '菜单创建成功')
  }),
)

router.put(
  '/:id',
  requirePermission('system:menu:list'),
  audit('菜单管理', '编辑菜单'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '菜单 ID')
    const body = parseSchema(menuSchema, req.body)
    const menu = await getMenuById(id)
    if (!menu) throw new HttpError(404, '菜单不存在')

    await validateParent(body.parentId, id)

    const [existing] = await pool.query(
      'SELECT id FROM menus WHERE name = ? AND id <> ? LIMIT 1',
      [body.name, id],
    )
    if (existing.length) throw new HttpError(400, '路由名称已存在，请更换')

    await pool.query(
      `UPDATE menus
          SET parent_id = ?, title = ?, name = ?, path = ?, icon = ?,
              type = ?, permission = ?, sort = ?, status = ?
        WHERE id = ?`,
      [
        body.parentId || null,
        body.title,
        body.name,
        body.path || '',
        body.icon,
        body.type,
        body.permission || '',
        body.sort,
        body.status,
        id,
      ],
    )

    const updated = await getMenuById(id)
    ok(res, toMenuRecord(updated), '菜单已更新')
  }),
)

router.delete(
  '/:id',
  requirePermission('system:menu:list'),
  audit('菜单管理', '删除菜单'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '菜单 ID')
    const menu = await getMenuById(id)
    if (!menu) throw new HttpError(404, '菜单不存在')

    const [[{ childCount }]] = await pool.query(
      'SELECT COUNT(*) AS childCount FROM menus WHERE parent_id = ?',
      [id],
    )
    if (Number(childCount) > 0) throw new HttpError(400, '请先删除下级菜单')

    await pool.query('DELETE FROM menus WHERE id = ?', [id])
    ok(res, null, '菜单已删除')
  }),
)

export default router
