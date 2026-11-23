import { pool } from '../db.js'
import { getClientIp, guessLocation, parseUserAgent } from './request-meta.js'

export async function writeLoginLog({ req, userId = null, username, status, message }) {
  try {
    const ip = getClientIp(req)
    const ua = req.headers['user-agent'] || ''
    const { browser, os } = parseUserAgent(ua)
    await pool.query(
      `INSERT INTO login_logs
         (user_id, username, ip, location, browser, os, status, message)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
      [userId, username || '未知', ip, guessLocation(ip), browser, os, status, message],
    )
  } catch (error) {
    console.error('[login-log] write failed:', error.message)
  }
}
