import { connectDatabase, runSchemaAndSeed } from './db-runner.js'

const connection = await connectDatabase()

try {
  await connection.query('SET FOREIGN_KEY_CHECKS = 0')
  await connection.query(`
    DROP TABLE IF EXISTS error_logs, operation_logs, login_logs, notifications, orders, menus,
      role_permissions, permissions, users, roles
  `)
  await connection.query('SET FOREIGN_KEY_CHECKS = 1')
  await runSchemaAndSeed(connection)
  console.log('数据库已重建并重新写入种子数据。')
} finally {
  await connection.end()
}
