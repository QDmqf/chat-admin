import express from 'express'
import cors from 'cors'
import { randomUUID } from 'node:crypto'
import { config } from './config.js'
import { pool } from './db.js'
import authRouter from './routes/auth.js'
import notificationsRouter from './routes/notifications.js'
import usersRouter from './routes/users.js'
import rolesRouter from './routes/roles.js'
import permissionsRouter from './routes/permissions.js'
import menusRouter from './routes/menus.js'
import ordersRouter from './routes/orders.js'
import logsRouter from './routes/logs.js'
import { errorHandler, notFoundHandler } from './middleware/error-handler.js'

const app = express()

app.set('trust proxy', true)
app.disable('x-powered-by')
app.use((req, res, next) => {
  req.traceId = String(req.headers['x-request-id'] || randomUUID()).slice(0, 64)
  res.setHeader('X-Request-Id', req.traceId)
  next()
})
app.use(
  cors({
    origin: config.corsOrigins,
    methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
    allowedHeaders: ['Content-Type', 'Authorization', 'X-Request-Id'],
  }),
)
app.use(express.json({ limit: '1mb' }))

app.get('/api/health', async (req, res) => {
  try {
    await pool.query('SELECT 1')
    res.json({ code: 200, message: 'ok', data: { status: 'up', database: 'up' } })
  } catch {
    res.status(503).json({ code: 503, message: '数据库不可用', data: { status: 'down' } })
  }
})

app.use('/api/auth', authRouter)
app.use('/api/notifications', notificationsRouter)
app.use('/api/system/users', usersRouter)
app.use('/api/system/roles', rolesRouter)
app.use('/api/system/permissions', permissionsRouter)
app.use('/api/system/menus', menusRouter)
app.use('/api/business/orders', ordersRouter)
app.use('/api/monitor', logsRouter)

app.use(notFoundHandler)
app.use(errorHandler)

const server = app.listen(config.port, async () => {
  try {
    await pool.query('SELECT 1')
    console.log(`ChatAdmin API running at http://127.0.0.1:${config.port}/api`)
    console.log('Database connection OK')
  } catch (error) {
    console.error('Database connection failed:', error.message)
  }
})

let shuttingDown = false

function shutdown(signal) {
  // 终止时可能重复收到 SIGINT/SIGTERM，关闭流程必须幂等
  if (shuttingDown) {
    console.log(`${signal} received again, shutdown already in progress`)
    return
  }
  shuttingDown = true
  console.log(`\n${signal} received, shutting down...`)

  const forceExitTimer = setTimeout(() => {
    console.error('Graceful shutdown timed out, forcing exit')
    process.exit(1)
  }, 10000)

  server.close(async (error) => {
    clearTimeout(forceExitTimer)
    try {
      await pool.end()
    } catch (closeError) {
      console.error('Failed to close database pool:', closeError.message)
    }

    if (error) {
      console.error('Failed to close HTTP server:', error.message)
      process.exit(1)
    }
    process.exit(0)
  })
}

process.on('SIGINT', () => shutdown('SIGINT'))
process.on('SIGTERM', () => shutdown('SIGTERM'))

export default app
