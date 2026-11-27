import axios, { AxiosError, type AxiosRequestConfig } from 'axios'
import { message } from 'ant-design-vue'
import type { ApiResponse } from '@/types'
import { getToken, removeToken } from '@/utils/storage'

const statusMessageMap: Record<number, string> = {
  400: '请求参数有误',
  401: '登录状态已过期，请重新登录',
  403: '当前账号没有操作权限',
  404: '请求的资源不存在',
  408: '请求超时，请稍后重试',
  429: '请求过于频繁，请稍后再试',
  500: '服务器开小差了，请稍后重试',
  502: '网关异常',
  503: '服务暂不可用',
  504: '网关超时',
}

let redirecting = false

function redirectToLogin(): void {
  if (redirecting || window.location.pathname.startsWith('/login')) return
  redirecting = true
  removeToken()
  const redirect = encodeURIComponent(window.location.pathname + window.location.search)
  message.warning('登录状态已过期，请重新登录')
  window.setTimeout(() => {
    window.location.replace(`/login?redirect=${redirect}`)
  }, 300)
}

const httpService = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json;charset=UTF-8',
  },
})

httpService.interceptors.request.use(
  (config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    config.headers['X-Request-Id'] = `chat-admin-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
    return config
  },
  (error) => Promise.reject(error),
)

httpService.interceptors.response.use(
  (response) => {
    if (response.config.responseType === 'blob') return response.data

    const payload = response.data as ApiResponse
    if (!payload || typeof payload.code !== 'number') {
      return payload
    }

    if (payload.code !== 200) {
      if (payload.code === 401) {
        redirectToLogin()
      } else {
        message.error(payload.message || '请求失败')
      }
      return Promise.reject(new Error(payload.message || '请求失败'))
    }

    return payload.data
  },
  (error: AxiosError<ApiResponse>) => {
    const status = error.response?.status
    const statusCode = status ?? 0
    const responseBody = error.response?.data as (ApiResponse & { detail?: string }) | undefined
    const serverMessage = responseBody?.message || responseBody?.detail
    const isCancelled = error.code === 'ERR_CANCELED'

    if (isCancelled) {
      return Promise.reject(error)
    }

    if (status === 401) {
      redirectToLogin()
      return Promise.reject(error)
    }

    if (!error.response) {
      message.error(error.code === 'ECONNABORTED' ? '请求超时，请稍后重试' : '网络连接异常，请检查网络')
      return Promise.reject(error)
    }

    message.error(serverMessage || statusMessageMap[statusCode] || '请求失败，请稍后重试')
    return Promise.reject(error)
  },
)

/**
 * 拦截器已经把响应中的 data 解包，因此这里显式指定 Axios 的返回泛型，
 * 让业务层直接拿到 `Promise<T>`，避免每个接口都写 AxiosResponse<T>。
 */
class HttpClient {
  request<T>(config: AxiosRequestConfig): Promise<T> {
    return httpService.request(config) as unknown as Promise<T>
  }

  get<T>(url: string, params?: unknown, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, url, method: 'GET', params })
  }

  post<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, url, method: 'POST', data })
  }

  put<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, url, method: 'PUT', data })
  }

  delete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, url, method: 'DELETE' })
  }
}

export const http = new HttpClient()
export { httpService }
