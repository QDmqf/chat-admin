const PREFIX = 'chat-admin:'

export const TOKEN_KEY = `${PREFIX}token`
export const REFRESH_TOKEN_KEY = `${PREFIX}refresh-token`
export const USER_KEY = `${PREFIX}user`
export const APP_SETTINGS_KEY = `${PREFIX}app-settings`

export function getStorage<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : fallback
  } catch {
    return fallback
  }
}

export function setStorage(key: string, value: unknown): void {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // 忽略存储异常（隐私模式 / 容量已满）
  }
}

export function removeStorage(key: string): void {
  localStorage.removeItem(key)
}

export function getToken(): string {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function removeToken(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}
