import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import mysql from 'mysql2/promise'
import { config } from '../src/config.js'

const currentDir = path.dirname(fileURLToPath(import.meta.url))
const schemaSql = fs.readFileSync(path.resolve(currentDir, '../sql/schema.sql'), 'utf8')
const seedSql = fs.readFileSync(path.resolve(currentDir, '../sql/seed.sql'), 'utf8')

export async function connectDatabase() {
  return mysql.createConnection({
    ...config.db,
    charset: 'utf8mb4',
    timezone: '+08:00',
    multipleStatements: true,
  })
}

export async function runSchemaAndSeed(connection) {
  await connection.query(schemaSql)
  await connection.query(seedSql)
}

export { schemaSql, seedSql }
