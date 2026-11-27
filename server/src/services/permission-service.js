import { pool } from '../db.js'

export async function getAllPermissionRows() {
  const [rows] = await pool.query(
    'SELECT id, parent_id, code, title, sort FROM permissions ORDER BY sort ASC, id ASC',
  )
  return rows
}

export async function getActionPermissionCodes(codes) {
  if (!codes?.length) return []
  const placeholders = codes.map(() => '?').join(', ')
  const [rows] = await pool.query(
    `SELECT code
       FROM permissions
      WHERE code IN (${placeholders})
        AND code NOT IN ('system', 'business', 'monitor', 'agent')`,
    codes,
  )
  return rows.map((row) => row.code)
}

export async function replaceRolePermissions(connection, roleId, codes) {
  await connection.query('DELETE FROM role_permissions WHERE role_id = ?', [roleId])
  if (!codes.length) return

  const placeholders = codes.map(() => '?').join(', ')
  await connection.query(
    `INSERT INTO role_permissions (role_id, permission_id)
     SELECT ?, id FROM permissions WHERE code IN (${placeholders})`,
    [roleId, ...codes],
  )
}
