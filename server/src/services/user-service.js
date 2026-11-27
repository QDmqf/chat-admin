import { pool } from '../db.js'

export async function findUserByUsername(username) {
  const [rows] = await pool.query(
    `SELECT u.*, r.code AS role_code, r.name AS role_name
       FROM users u
       JOIN roles r ON r.id = u.role_id
      WHERE u.username = ?
      LIMIT 1`,
    [username],
  )
  return rows[0] || null
}

export async function findUserById(id) {
  const [rows] = await pool.query(
    `SELECT u.*, r.code AS role_code, r.name AS role_name
       FROM users u
       JOIN roles r ON r.id = u.role_id
      WHERE u.id = ?
      LIMIT 1`,
    [id],
  )
  return rows[0] || null
}

export async function getRolePermissions(roleId, roleCode) {
  if (roleCode === 'admin') return ['*:*:*']

  const [rows] = await pool.query(
    `SELECT p.code
       FROM permissions p
       JOIN role_permissions rp ON rp.permission_id = p.id
      WHERE rp.role_id = ?
      ORDER BY p.sort ASC, p.id ASC`,
    [roleId],
  )
  return rows.map((row) => row.code)
}

export async function getRoleActionPermissions(roleId) {
  const [rows] = await pool.query(
    `SELECT p.code
       FROM permissions p
       JOIN role_permissions rp ON rp.permission_id = p.id
      WHERE rp.role_id = ?
        AND p.code NOT IN ('system', 'business', 'monitor', 'agent')
      ORDER BY p.sort ASC, p.id ASC`,
    [roleId],
  )
  return rows.map((row) => row.code)
}

export async function assertRoleExists(roleCode) {
  const [rows] = await pool.query(
    'SELECT id, code, name, status FROM roles WHERE code = ? LIMIT 1',
    [roleCode],
  )
  return rows[0] || null
}
