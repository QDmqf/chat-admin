import { connectDatabase, runSchemaAndSeed } from './db-runner.js'

const connection = await connectDatabase()

try {
  const [existing] = await connection.query("SHOW TABLES LIKE 'roles'")
  if (existing.length) {
    console.log('数据库已初始化，跳过 schema/seed。如需重建，请执行 npm run db:reset。')
    process.exit(0)
  }

  await runSchemaAndSeed(connection)
  const [[{ userCount }]] = await connection.query('SELECT COUNT(*) AS userCount FROM users')
  const [[{ orderCount }]] = await connection.query('SELECT COUNT(*) AS orderCount FROM orders')
  console.log(`数据库初始化完成：users=${userCount}, orders=${orderCount}`)
} finally {
  await connection.end()
}
