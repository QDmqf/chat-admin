import dotenv from 'dotenv'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const currentDir = path.dirname(fileURLToPath(import.meta.url))
dotenv.config({ path: path.resolve(currentDir, '../.env'), quiet: true })

process.env.TZ = process.env.TZ || 'Asia/Shanghai'

const requiredKeys = ['DB_HOST', 'DB_PORT', 'DB_USER', 'DB_PASSWORD', 'DB_NAME', 'JWT_SECRET']
const missing = requiredKeys.filter((key) => !process.env[key])
if (missing.length) {
  throw new Error(`缺少环境变量: ${missing.join(', ')}`)
}

function durationToSeconds(value, fallbackSeconds) {
  if (!value) return fallbackSeconds
  if (/^\d+$/.test(value)) return Number(value)
  const match = /^(\d+)([smhd])$/.exec(value)
  if (!match) return fallbackSeconds
  const amount = Number(match[1])
  const unit = match[2]
  const multipliers = { s: 1, m: 60, h: 3600, d: 86400 }
  return amount * multipliers[unit]
}

export const config = {
  port: Number(process.env.PORT || 3000),
  db: {
    host: process.env.DB_HOST,
    port: Number(process.env.DB_PORT),
    user: process.env.DB_USER,
    password: process.env.DB_PASSWORD,
    database: process.env.DB_NAME,
  },
  jwt: {
    secret: process.env.JWT_SECRET,
    expiresIn: process.env.JWT_EXPIRES_IN || '2h',
    refreshExpiresIn: process.env.JWT_REFRESH_EXPIRES_IN || '7d',
    expiresInSeconds: durationToSeconds(process.env.JWT_EXPIRES_IN || '2h', 7200),
  },
  corsOrigins: (process.env.CORS_ORIGIN || 'http://localhost:5173,http://127.0.0.1:5173')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean),
  defaultPassword: 'Chat@123456',
  avatarColors: [
    '#6366f1',
    '#0ea5e9',
    '#14b8a6',
    '#f59e0b',
    '#ec4899',
    '#8b5cf6',
    '#22c55e',
    '#f97316',
  ],
}
