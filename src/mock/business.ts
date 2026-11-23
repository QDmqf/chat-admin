import type MockAdapter from 'axios-mock-adapter'
import dayjs from 'dayjs'
import type { OrderFormPayload, OrderQuery } from '@/types'
import { loginLogs, operationLogs, orders } from './db'
import {
  bodyOf,
  businessError,
  getAccount,
  ok,
  paginate,
  queryOf,
  unauthorized,
} from './helpers'

export function registerBusinessMocks(mock: MockAdapter): void {
  mock.onGet('/business/orders/stats').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    return ok({
      total: orders.length,
      totalAmount: orders.reduce((sum, item) => sum + item.amount, 0),
      paid: orders.filter((item) => item.status === 'paid').length,
      pending: orders.filter((item) => item.status === 'pending').length,
      refunding: orders.filter((item) => item.status === 'refunding').length,
      today: orders.filter((item) =>
        item.createdAt.startsWith(dayjs().format('YYYY-MM-DD')),
      ).length,
    })
  })

  mock.onGet('/business/orders').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const params = queryOf(config) as unknown as OrderQuery & Record<string, string>
    const page = Number(params.page || 1)
    const pageSize = Number(params.pageSize || 10)
    const keyword = (params.keyword || '').trim().toLowerCase()
    let list = [...orders]

    if (keyword) {
      list = list.filter((item) =>
        [item.orderNo, item.customer, item.phone, item.product, item.channel].some((value) =>
          value.toLowerCase().includes(keyword),
        ),
      )
    }
    if (params.status) list = list.filter((item) => item.status === params.status)
    list.sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1))
    return ok(paginate(list, page, pageSize))
  })

  mock.onPost('/business/orders').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const body = bodyOf<OrderFormPayload>(config)
    if (!body.customer?.trim() || !body.product?.trim()) {
      return businessError('客户姓名与产品不能为空')
    }
    if (!/^1[3-9]\d{9}$/.test(body.phone || '')) {
      return businessError('客户手机号格式不正确')
    }
    const amount = Number(body.amount)
    if (!Number.isFinite(amount) || amount <= 0) {
      return businessError('订单金额必须大于 0')
    }

    const maxId = orders.reduce((max, item) => Math.max(max, item.id), 0)
    const record = {
      id: maxId + 1,
      orderNo: `CA${dayjs().format('YYYYMMDD')}${String(maxId + 1).padStart(4, '0')}`,
      customer: body.customer.trim(),
      phone: body.phone,
      product: body.product,
      amount,
      status: body.status,
      payMethod: body.payMethod,
      channel: body.channel,
      createdAt: dayjs().format('YYYY-MM-DD HH:mm:ss'),
    }
    orders.unshift(record)
    return ok(record, '订单创建成功')
  })

  mock.onPut(/^\/business\/orders\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const index = orders.findIndex((item) => item.id === id)
    if (index === -1) return businessError('订单不存在')
    const body = bodyOf<OrderFormPayload>(config)
    if (!body.customer?.trim() || !body.product?.trim()) {
      return businessError('客户姓名与产品不能为空')
    }
    if (!/^1[3-9]\d{9}$/.test(body.phone || '')) {
      return businessError('客户手机号格式不正确')
    }
    const amount = Number(body.amount)
    if (!Number.isFinite(amount) || amount <= 0) {
      return businessError('订单金额必须大于 0')
    }
    orders[index] = {
      ...orders[index],
      customer: body.customer.trim(),
      phone: body.phone,
      product: body.product,
      amount,
      status: body.status,
      payMethod: body.payMethod,
      channel: body.channel,
    }
    return ok(orders[index], '订单已更新')
  })

  mock.onDelete(/^\/business\/orders\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const index = orders.findIndex((item) => item.id === id)
    if (index === -1) return businessError('订单不存在')
    orders.splice(index, 1)
    return ok(null, '订单已删除')
  })

  mock.onGet('/monitor/login-logs').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const params = queryOf(config)
    const page = Number(params.page || 1)
    const pageSize = Number(params.pageSize || 10)
    const keyword = (params.keyword || '').toLowerCase()
    let list = [...loginLogs]
    if (keyword) {
      list = list.filter((item) =>
        [item.username, item.ip, item.location, item.browser, item.os].some((value) =>
          value.toLowerCase().includes(keyword),
        ),
      )
    }
    if (params.status) list = list.filter((item) => item.status === params.status)
    return ok(paginate(list, page, pageSize))
  })

  mock.onGet('/monitor/operation-logs').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const params = queryOf(config)
    const page = Number(params.page || 1)
    const pageSize = Number(params.pageSize || 10)
    const keyword = (params.keyword || '').toLowerCase()
    let list = [...operationLogs]
    if (keyword) {
      list = list.filter((item) =>
        [item.operator, item.module, item.action, item.path, item.ip].some((value) =>
          value.toLowerCase().includes(keyword),
        ),
      )
    }
    if (params.status) list = list.filter((item) => item.status === params.status)
    return ok(paginate(list, page, pageSize))
  })
}

