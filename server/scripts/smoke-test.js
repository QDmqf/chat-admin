import assert from 'node:assert/strict'

const BASE = process.env.API_BASE_URL || 'http://127.0.0.1:3000/api'
const results = []
let adminToken = ''
let operatorToken = ''
let createdUserId = null
let createdRoleId = null
let createdMenuId = null
let createdOrderId = null
let createdMenuParentId = null

async function api(path, { method = 'GET', token = '', body, expected = 200 } = {}) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(BASE + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  let payload = null
  try {
    payload = await response.json()
  } catch {
    payload = null
  }
  if (response.status !== expected) {
    throw new Error(`${method} ${path} expected HTTP ${expected}, got ${response.status}: ${JSON.stringify(payload)}`)
  }
  return payload
}

async function run(name, fn) {
  try {
    await fn()
    results.push({ name, ok: true })
    console.log('PASS', name)
  } catch (error) {
    results.push({ name, ok: false, error: error.message })
    console.log('FAIL', name, '-', error.message)
  }
}

await run('health check', async () => {
  const payload = await api('/health')
  assert.equal(payload.data.database, 'up')
})

await run('admin login and wrong password', async () => {
  const bad = await api('/auth/login', {
    method: 'POST',
    body: { username: 'admin', password: 'wrong-password' },
    expected: 400,
  })
  assert.equal(bad.code, 400)

  const payload = await api('/auth/login', {
    method: 'POST',
    body: { username: 'admin', password: 'admin123' },
  })
  assert.ok(payload.data.token)
  assert.deepEqual(payload.data.user.permissions, ['*:*:*'])
  adminToken = payload.data.token
})

await run('profile get/update and password change', async () => {
  const profile = await api('/auth/profile', { token: adminToken })
  assert.equal(profile.data.username, 'admin')
  const oldBio = profile.data.bio

  const updated = await api('/auth/profile', {
    method: 'PUT',
    token: adminToken,
    body: {
      name: profile.data.name,
      email: profile.data.email,
      phone: profile.data.phone,
      department: profile.data.department,
      bio: 'API smoke test bio',
      location: '上海 · 徐汇',
    },
  })
  assert.equal(updated.data.bio, 'API smoke test bio')

  await api('/auth/password', {
    method: 'PUT',
    token: adminToken,
    body: { oldPassword: 'admin123', newPassword: 'adminTemp123' },
  })
  await api('/auth/password', {
    method: 'PUT',
    token: adminToken,
    body: { oldPassword: 'adminTemp123', newPassword: 'admin123' },
  })

  await api('/auth/profile', {
    method: 'PUT',
    token: adminToken,
    body: {
      name: profile.data.name,
      email: profile.data.email,
      phone: profile.data.phone,
      department: profile.data.department,
      bio: oldBio || '',
      location: profile.data.location || '上海 · 徐汇',
    },
  })
})

await run('notifications list and read-all', async () => {
  const list = await api('/notifications', { token: adminToken })
  assert.ok(Array.isArray(list.data))
  assert.ok(list.data.length >= 1)
  await api('/notifications/read-all', { method: 'PUT', token: adminToken })
  const after = await api('/notifications', { token: adminToken })
  assert.equal(after.data.every((item) => item.read), true)
})

await run('users list/create/update/reset/delete and batch delete', async () => {
  const list = await api('/system/users?page=1&pageSize=10', { token: adminToken })
  assert.equal(list.data.page, 1)
  assert.ok(list.data.total >= 2)

  const created = await api('/system/users', {
    method: 'POST',
    token: adminToken,
    body: {
      name: 'API测试用户',
      username: 'api_test_user',
      email: 'api_test_user@chatadmin.cn',
      phone: '13900001111',
      department: '技术中心',
      roleCode: 'operator',
      status: 'active',
    },
  })
  createdUserId = created.data.id
  assert.equal(created.data.username, 'api_test_user')
  assert.equal(created.data.lastLogin, '-')

  await api('/system/users', {
    method: 'POST',
    token: adminToken,
    body: {
      name: '重复账号',
      username: 'api_test_user',
      email: 'duplicate@chatadmin.cn',
      phone: '13900002222',
      department: '技术中心',
      roleCode: 'operator',
      status: 'active',
    },
    expected: 400,
  })

  const updated = await api(`/system/users/${createdUserId}`, {
    method: 'PUT',
    token: adminToken,
    body: {
      name: 'API测试用户改',
      username: 'api_test_user',
      email: 'api_test_user_2@chatadmin.cn',
      phone: '13900001112',
      department: '产品设计部',
      roleCode: 'operator',
      status: 'disabled',
    },
  })
  assert.equal(updated.data.name, 'API测试用户改')
  assert.equal(updated.data.status, 'disabled')

  await api(`/system/users/${createdUserId}/reset-password`, {
    method: 'POST',
    token: adminToken,
  })

  const login = await api('/auth/login', {
    method: 'POST',
    body: { username: 'api_test_user', password: 'Chat@123456' },
    expected: 403,
  })
  assert.equal(login.code, 403)

  const first = await api('/system/users', {
    method: 'POST',
    token: adminToken,
    body: {
      name: '批量一',
      username: 'api_batch_1',
      email: 'api_batch_1@chatadmin.cn',
      phone: '13900003331',
      department: '技术中心',
      roleCode: 'operator',
      status: 'active',
    },
  })
  const second = await api('/system/users', {
    method: 'POST',
    token: adminToken,
    body: {
      name: '批量二',
      username: 'api_batch_2',
      email: 'api_batch_2@chatadmin.cn',
      phone: '13900003332',
      department: '技术中心',
      roleCode: 'operator',
      status: 'active',
    },
  })
  const batch = await api('/system/users/batch-delete', {
    method: 'POST',
    token: adminToken,
    body: { ids: [first.data.id, second.data.id] },
  })
  assert.equal(batch.data.count, 2)

  await api(`/system/users/${createdUserId}`, { method: 'DELETE', token: adminToken })
  createdUserId = null
})

await run('roles and permission tree CRUD', async () => {
  const list = await api('/system/roles', { token: adminToken })
  assert.ok(list.data.some((role) => role.code === 'operator'))
  const tree = await api('/system/permissions', { token: adminToken })
  assert.ok(tree.data.some((node) => node.key === 'business'))

  const created = await api('/system/roles', {
    method: 'POST',
    token: adminToken,
    body: {
      name: 'API测试角色',
      code: 'api_test_role',
      description: 'smoke test role',
      color: '#0ea5e9',
      status: 'active',
      permissions: ['profile:view', 'business:order:list'],
    },
  })
  createdRoleId = created.data.id
  assert.equal(created.data.code, 'api_test_role')
  assert.equal(created.data.memberCount, 0)

  const updated = await api(`/system/roles/${createdRoleId}`, {
    method: 'PUT',
    token: adminToken,
    body: {
      name: 'API测试角色改',
      code: 'api_test_role',
      description: 'smoke test role updated',
      color: '#14b8a6',
      status: 'active',
    },
  })
  assert.equal(updated.data.name, 'API测试角色改')

  await api(`/system/roles/${createdRoleId}/permissions`, {
    method: 'PUT',
    token: adminToken,
    body: { permissions: ['profile:view', 'business:order:list', 'business:order:add'] },
  })

  const afterPermissions = await api('/system/roles', { token: adminToken })
  const role = afterPermissions.data.find((item) => item.id === createdRoleId)
  assert.ok(role.permissions.includes('business:order:add'))

  await api(`/system/roles/${createdRoleId}`, { method: 'DELETE', token: adminToken })
  createdRoleId = null
})

await run('menus tree and CRUD', async () => {
  const tree = await api('/system/menus', { token: adminToken })
  const business = tree.data.find((item) => item.path === '/business')
  assert.ok(business)
  createdMenuParentId = business.id

  const created = await api('/system/menus', {
    method: 'POST',
    token: adminToken,
    body: {
      parentId: createdMenuParentId,
      title: 'API测试菜单',
      name: 'ApiTestMenu',
      path: '/business/api-test',
      icon: 'menu',
      type: 'menu',
      permission: 'business:order:list',
      sort: 9,
      status: 'active',
    },
  })
  createdMenuId = created.data.id
  assert.equal(created.data.parentId, createdMenuParentId)

  const updated = await api(`/system/menus/${createdMenuId}`, {
    method: 'PUT',
    token: adminToken,
    body: {
      parentId: createdMenuParentId,
      title: 'API测试菜单改',
      name: 'ApiTestMenu',
      path: '/business/api-test-2',
      icon: 'menu',
      type: 'menu',
      permission: 'business:order:list',
      sort: 10,
      status: 'active',
    },
  })
  assert.equal(updated.data.title, 'API测试菜单改')

  await api(`/system/menus/${createdMenuId}`, { method: 'DELETE', token: adminToken })
  createdMenuId = null
})

await run('orders CRUD and stats', async () => {
  const statsBefore = await api('/business/orders/stats', { token: adminToken })
  const list = await api('/business/orders?page=1&pageSize=5', { token: adminToken })
  assert.ok(Array.isArray(list.data.list))

  const created = await api('/business/orders', {
    method: 'POST',
    token: adminToken,
    body: {
      customer: 'API测试客户',
      phone: '13800138000',
      product: '企业版 · 年度套餐',
      amount: 3288.5,
      status: 'pending',
      payMethod: '微信支付',
      channel: '官网自助',
    },
  })
  createdOrderId = created.data.id
  assert.ok(created.data.orderNo.startsWith('CA'))
  assert.equal(created.data.amount, 3288.5)

  const updated = await api(`/business/orders/${createdOrderId}`, {
    method: 'PUT',
    token: adminToken,
    body: {
      customer: 'API测试客户改',
      phone: '13800138001',
      product: '专业版 · 月度套餐',
      amount: 999,
      status: 'paid',
      payMethod: '支付宝',
      channel: '销售直签',
    },
  })
  assert.equal(updated.data.customer, 'API测试客户改')
  assert.equal(updated.data.status, 'paid')

  const statsAfterCreate = await api('/business/orders/stats', { token: adminToken })
  assert.equal(statsAfterCreate.data.total, statsBefore.data.total + 1)

  await api(`/business/orders/${createdOrderId}`, { method: 'DELETE', token: adminToken })
  createdOrderId = null

  const statsAfterDelete = await api('/business/orders/stats', { token: adminToken })
  assert.equal(statsAfterDelete.data.total, statsBefore.data.total)
})

await run('logs list', async () => {
  await new Promise((resolve) => setTimeout(resolve, 250))
  const loginLogs = await api('/monitor/login-logs?page=1&pageSize=10', { token: adminToken })
  assert.ok(loginLogs.data.total >= 1)
  const operationLogs = await api('/monitor/operation-logs?page=1&pageSize=10', { token: adminToken })
  assert.ok(operationLogs.data.total >= 1)
})

await run('operator permissions and 401/403', async () => {
  await api('/auth/profile', { expected: 401 })
  const login = await api('/auth/login', {
    method: 'POST',
    body: { username: 'operator', password: 'operator123' },
  })
  operatorToken = login.data.token
  assert.ok(login.data.user.permissions.includes('business:order:list'))
  await api('/business/orders?page=1&pageSize=5', { token: operatorToken })
  await api('/system/users', { token: operatorToken, expected: 403 })
  await api('/auth/logout', { method: 'POST', token: operatorToken })
})

// Ensure cleanup even if one step failed
try {
  if (createdOrderId) await api(`/business/orders/${createdOrderId}`, { method: 'DELETE', token: adminToken })
} catch {}
try {
  if (createdMenuId) await api(`/system/menus/${createdMenuId}`, { method: 'DELETE', token: adminToken })
} catch {}
try {
  if (createdRoleId) await api(`/system/roles/${createdRoleId}`, { method: 'DELETE', token: adminToken })
} catch {}
try {
  if (createdUserId) await api(`/system/users/${createdUserId}`, { method: 'DELETE', token: adminToken })
} catch {}

const failed = results.filter((item) => !item.ok)
console.log(`\n${results.length - failed.length}/${results.length} checks passed`)
if (failed.length) {
  console.error(failed)
  process.exit(1)
}
