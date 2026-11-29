import { Router } from 'express'
import dayjs from 'dayjs'
import { z } from 'zod'
import { pool } from '../db.js'
import { authenticate } from '../middleware/auth.js'
import { requirePermission } from '../middleware/permission.js'
import { audit } from '../middleware/operation-log.js'
import { asyncHandler, HttpError } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { parseId, parsePagination, pageResult } from '../utils/pagination.js'
import { parseSchema } from '../utils/validation.js'
import { toOrderRecord } from '../utils/serializers.js'

const router = Router()
router.use(authenticate)

const orderStatuses = ['paid', 'pending', 'refunding', 'closed']
const payMethods = ['微信支付', '支付宝', '银行卡', '余额支付']
const channels = ['官网自助', '销售直签', '代理商', '小程序']

const orderSchema = z.object({
  customer: z.string().trim().min(1, '请输入客户姓名').max(50, '客户姓名过长'),
  phone: z.string().regex(/^1[3-9]\d{9}$/, '客户手机号格式不正确'),
  product: z.string().trim().min(1, '请选择购买产品').max(100, '产品名称过长'),
  amount: z.coerce
    .number()
    .positive('订单金额必须大于 0')
    .max(99999999.99, '订单金额过大')
    .refine((value) => Math.abs(value * 100 - Math.round(value * 100)) < 1e-6, {
      message: '订单金额最多保留两位小数',
    }),
  status: z.enum(orderStatuses, { message: '订单状态不正确' }),
  payMethod: z.enum(payMethods, { message: '支付方式不正确' }),
  channel: z.enum(channels, { message: '来源渠道不正确' }),
})

async function getOrderById(id) {
  const [rows] = await pool.query('SELECT * FROM orders WHERE id = ? LIMIT 1', [id])
  return rows[0] || null
}

router.get(
  '/stats',
  requirePermission('business:order:list'),
  asyncHandler(async (req, res) => {
    const [[row]] = await pool.query(
      `SELECT
         COUNT(*) AS total,
         COALESCE(SUM(amount), 0) AS totalAmount,
         COALESCE(SUM(status = 'paid'), 0) AS paid,
         COALESCE(SUM(status = 'pending'), 0) AS pending,
         COALESCE(SUM(status = 'refunding'), 0) AS refunding,
         COALESCE(SUM(DATE(created_at) = CURDATE()), 0) AS today
       FROM orders`,
    )

    ok(res, {
      total: Number(row.total),
      totalAmount: Number(row.totalAmount),
      paid: Number(row.paid),
      pending: Number(row.pending),
      refunding: Number(row.refunding),
      today: Number(row.today),
    })
  }),
)

router.get(
  '/:id',
  requirePermission('business:order:list'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '订单 ID')
    const order = await getOrderById(id)
    if (!order) throw new HttpError(404, '订单不存在')
    ok(res, toOrderRecord(order))
  }),
)

router.get(
  '/',
  requirePermission('business:order:list'),
  asyncHandler(async (req, res) => {
    const { page, pageSize, offset } = parsePagination(req.query)
    const keyword = String(req.query.keyword || '').trim()
    const status = String(req.query.status || '').trim()

    if (status && !orderStatuses.includes(status)) {
      throw new HttpError(400, '订单状态不正确')
    }

    const conditions = []
    const params = []

    if (keyword) {
      const like = `%${keyword}%`
      conditions.push(
        '(order_no LIKE ? OR customer LIKE ? OR phone LIKE ? OR product LIKE ? OR channel LIKE ?)',
      )
      params.push(like, like, like, like, like)
    }
    if (status) {
      conditions.push('status = ?')
      params.push(status)
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : ''
    const [countRows] = await pool.query(`SELECT COUNT(*) AS total FROM orders ${where}`, params)
    const [rows] = await pool.query(
      `SELECT * FROM orders ${where} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?`,
      [...params, pageSize, offset],
    )

    ok(res, pageResult(rows.map(toOrderRecord), countRows[0].total, page, pageSize))
  }),
)

// 智能助手确认 create_order 与订单页面复用此接口：权限、字段校验和业务事务保持一致。
router.post(
  '/',
  requirePermission('business:order:add'),
  audit('订单管理', '新增订单'),
  asyncHandler(async (req, res) => {
    const body = parseSchema(orderSchema, req.body)
    const connection = await pool.getConnection()
    let orderId
    try {
      await connection.beginTransaction()
      const tempOrderNo = `TMP${Date.now()}${Math.floor(Math.random() * 10000)
        .toString()
        .padStart(4, '0')}`
      const [result] = await connection.query(
        `INSERT INTO orders (order_no, customer, phone, product, amount, status, pay_method, channel)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
        [
          tempOrderNo,
          body.customer,
          body.phone,
          body.product,
          body.amount,
          body.status,
          body.payMethod,
          body.channel,
        ],
      )
      orderId = result.insertId
      const orderNo = `CA${dayjs().format('YYYYMMDD')}${String(orderId).padStart(4, '0')}`
      await connection.query('UPDATE orders SET order_no = ? WHERE id = ?', [orderNo, orderId])
      await connection.commit()
    } catch (error) {
      await connection.rollback()
      throw error
    } finally {
      connection.release()
    }

    const order = await getOrderById(orderId)
    ok(res, toOrderRecord(order), '订单创建成功')
  }),
)

router.put(
  '/:id',
  requirePermission('business:order:edit'),
  audit('订单管理', '编辑订单'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '订单 ID')
    const body = parseSchema(orderSchema, req.body)
    const order = await getOrderById(id)
    if (!order) throw new HttpError(404, '订单不存在')

    await pool.query(
      `UPDATE orders
          SET customer = ?, phone = ?, product = ?, amount = ?,
              status = ?, pay_method = ?, channel = ?
        WHERE id = ?`,
      [
        body.customer,
        body.phone,
        body.product,
        body.amount,
        body.status,
        body.payMethod,
        body.channel,
        id,
      ],
    )

    const updated = await getOrderById(id)
    ok(res, toOrderRecord(updated), '订单已更新')
  }),
)

router.delete(
  '/:id',
  requirePermission('business:order:delete'),
  audit('订单管理', '删除订单'),
  asyncHandler(async (req, res) => {
    const id = parseId(req.params.id, '订单 ID')
    const [result] = await pool.query('DELETE FROM orders WHERE id = ?', [id])
    if (!result.affectedRows) throw new HttpError(404, '订单不存在')
    ok(res, null, '订单已删除')
  }),
)

export default router
