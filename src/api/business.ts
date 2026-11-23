import { http } from './request'
import type {
  OrderFormPayload,
  OrderQuery,
  OrderRecord,
  OrderStats,
  PageResult,
} from '@/types'

export function getOrdersApi(params: OrderQuery) {
  return http.get<PageResult<OrderRecord>>('/business/orders', params)
}

export function getOrderStatsApi() {
  return http.get<OrderStats>('/business/orders/stats')
}

export function createOrderApi(data: OrderFormPayload) {
  return http.post<OrderRecord>('/business/orders', data)
}

export function updateOrderApi(id: number, data: OrderFormPayload) {
  return http.put<OrderRecord>(`/business/orders/${id}`, data)
}

export function deleteOrderApi(id: number) {
  return http.delete<void>(`/business/orders/${id}`)
}
