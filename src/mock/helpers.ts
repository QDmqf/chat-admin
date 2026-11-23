import type { AxiosRequestConfig } from 'axios'
import type { ApiResponse, PageResult } from '@/types'
import { findAccountByToken, mockAccounts } from './db'

type ReplyTuple<T> = [number, ApiResponse<T>]

export type MockAccount = (typeof mockAccounts)[number]

export function ok<T>(data: T, message = 'success'): ReplyTuple<T> {
  return [200, { code: 200, message, data }]
}

export function businessError<T = null>(message: string, code = 400): ReplyTuple<T | null> {
  return [200, { code, message, data: null }]
}

export function unauthorized<T = null>(message = '登录状态已过期，请重新登录'): ReplyTuple<T | null> {
  return [401, { code: 401, message, data: null }]
}

export function getAccount(config: AxiosRequestConfig): MockAccount | undefined {
  const raw = config.headers?.Authorization ?? config.headers?.authorization
  if (typeof raw !== 'string') return undefined
  const token = raw.replace(/^Bearer\s+/i, '').trim()
  return findAccountByToken(token)
}

export function paginate<T>(list: T[], page: number, pageSize: number): PageResult<T> {
  const safePage = Math.max(1, page)
  const safeSize = Math.max(1, pageSize)
  const start = (safePage - 1) * safeSize
  return {
    list: list.slice(start, start + safeSize),
    total: list.length,
    page: safePage,
    pageSize: safeSize,
  }
}

export function queryOf(config: AxiosRequestConfig): Record<string, string> {
  const params = (config.params || {}) as Record<string, unknown>
  return Object.fromEntries(
    Object.entries(params)
      .filter(([, value]) => value !== undefined && value !== null && value !== '')
      .map(([key, value]) => [key, String(value)]),
  )
}

export function bodyOf<T>(config: AxiosRequestConfig): T {
  if (typeof config.data === 'string') {
    try {
      return JSON.parse(config.data) as T
    } catch {
      return {} as T
    }
  }
  return (config.data || {}) as T
}

export function nowText(): string {
  return new Date().toISOString()
}

export function delay(ms = 200): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}
