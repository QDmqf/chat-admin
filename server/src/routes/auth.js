import { Router } from 'express'
import bcrypt from 'bcryptjs'
import jwt from 'jsonwebtoken'
import { z } from 'zod'
import { config } from '../config.js'
import { pool } from '../db.js'
import {
  findUserById,
  findUserByUsername,
  getRolePermissions,
} from '../services/user-service.js'
import { writeLoginLog } from '../utils/login-log.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { parseSchema } from '../utils/validation.js'
import { toUserProfile } from '../utils/serializers.js'
import { authenticate } from '../middleware/auth.js'

const router = Router()

const loginSchema = z.object({
  username: z.string().trim().min(1, '请输入登录账号').max(50, '登录账号过长'),
  password: z.string().min(6, '密码至少 6 位').max(100, '密码过长'),
  remember: z.boolean().optional(),
})

const profileSchema = z.object({
  name: z.string().trim().min(1, '请输入姓名').max(50, '姓名过长'),
  email: z.string().trim().email('邮箱格式不正确').max(120, '邮箱过长'),
  phone: z.string().regex(/^1[3-9]\d{9}$/, '手机号格式不正确'),
  department: z.string().trim().min(1, '请选择所属部门').max(64, '部门名称过长'),
  bio: z.string().max(160, '个人简介不能超过 160 个字符').optional().default(''),
  location: z.string().max(64, '所在城市不能超过 64 个字符').optional().default(''),
})

const passwordSchema = z.object({
  oldPassword: z.string().min(1, '请输入当前密码'),
  newPassword: z.string().min(6, '新密码至少需要 6 位').max(100, '新密码过长'),
})

router.post(
  '/login',
  asyncHandler(async (req, res) => {
    const body = parseSchema(loginSchema, req.body)
    const user = await findUserByUsername(body.username)

    if (!user) {
      await writeLoginLog({
        req,
        username: body.username,
        status: 'failed',
        message: '账号或密码错误',
      })
      throw new HttpError(400, '账号或密码错误，请检查后重试')
    }

    const passwordValid = await bcrypt.compare(body.password, user.password_hash)
    if (!passwordValid) {
      await writeLoginLog({
        req,
        userId: user.id,
        username: body.username,
        status: 'failed',
        message: '密码错误',
      })
      throw new HttpError(400, '账号或密码错误，请检查后重试')
    }

    if (user.status !== 'active') {
      await writeLoginLog({
        req,
        userId: user.id,
        username: body.username,
        status: 'failed',
        message: '账号已停用',
      })
      throw new HttpError(403, '账号已停用，请联系管理员')
    }

    const permissions = await getRolePermissions(user.role_id, user.role_code)
    const tokenPayload = {
      sub: user.id,
      username: user.username,
      roleCode: user.role_code,
    }
    const token = jwt.sign(tokenPayload, config.jwt.secret, {
      expiresIn: config.jwt.expiresIn,
    })
    const refreshToken = jwt.sign(tokenPayload, config.jwt.secret, {
      expiresIn: config.jwt.refreshExpiresIn,
    })

    await pool.query('UPDATE users SET last_login_at = NOW() WHERE id = ?', [user.id])
    user.last_login_at = new Date()

    await writeLoginLog({
      req,
      userId: user.id,
      username: user.username,
      status: 'success',
      message: '登录成功',
    })

    ok(
      res,
      {
        token,
        refreshToken,
        expiresIn: config.jwt.expiresInSeconds,
        user: toUserProfile(user, permissions),
      },
      '登录成功',
    )
  }),
)

router.use(authenticate)

router.post(
  '/logout',
  asyncHandler(async (req, res) => ok(res, null, '已安全退出')),
)

router.get(
  '/profile',
  asyncHandler(async (req, res) => {
    const user = await findUserById(req.user.id)
    if (!user) throw new HttpError(401, '用户不存在或已被删除')
    const permissions = await getRolePermissions(user.role_id, user.role_code)
    ok(res, toUserProfile(user, permissions))
  }),
)

router.put(
  '/profile',
  asyncHandler(async (req, res) => {
    const body = parseSchema(profileSchema, req.body)
    await pool.query(
      `UPDATE users
          SET name = ?, email = ?, phone = ?, department = ?, bio = ?, location = ?
        WHERE id = ?`,
      [body.name, body.email, body.phone, body.department, body.bio, body.location, req.user.id],
    )
    const user = await findUserById(req.user.id)
    const permissions = await getRolePermissions(user.role_id, user.role_code)
    ok(res, toUserProfile(user, permissions), '个人资料已更新')
  }),
)

router.put(
  '/password',
  asyncHandler(async (req, res) => {
    const body = parseSchema(passwordSchema, req.body)
    const user = await findUserById(req.user.id)
    if (!user) throw new HttpError(404, '用户不存在')

    const valid = await bcrypt.compare(body.oldPassword, user.password_hash)
    if (!valid) throw new HttpError(400, '原密码不正确')

    const passwordHash = await bcrypt.hash(body.newPassword, 10)
    await pool.query('UPDATE users SET password_hash = ? WHERE id = ?', [passwordHash, user.id])
    ok(res, null, '密码修改成功，请牢记新密码')
  }),
)

export default router
