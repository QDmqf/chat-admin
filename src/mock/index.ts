import MockAdapter from 'axios-mock-adapter'
import { httpService } from '@/api/request'
import { registerAuthMocks } from './auth'
import { registerSystemMocks } from './system'
import { registerBusinessMocks } from './business'

let initialized = false

export function setupMock(): void {
  if (initialized || import.meta.env.VITE_USE_MOCK !== 'true') return
  initialized = true

  const mock = new MockAdapter(httpService, {
    delayResponse: Number(import.meta.env.VITE_MOCK_DELAY || 380),
    onNoMatch: 'throwException',
  })

  registerAuthMocks(mock)
  registerSystemMocks(mock)
  registerBusinessMocks(mock)

  if (import.meta.env.DEV) {
    console.info(
      '%c ChatAdmin Mock %c 已启用 · 演示账号 admin / admin123 或 operator / operator123 ',
      'background:#6366f1;color:#fff;border-radius:4px 0 0 4px;padding:2px 6px;',
      'background:#eef2ff;color:#4f46e5;border-radius:0 4px 4px 0;padding:2px 6px;',
    )
  }
}
