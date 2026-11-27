import { formatDateTime, relativeTime } from './datetime.js'

export function toUserRecord(row) {
  return {
    id: Number(row.id),
    name: row.name,
    username: row.username,
    email: row.email,
    phone: row.phone,
    department: row.department,
    role: row.role_name,
    roleCode: row.role_code,
    status: row.status,
    avatarColor: row.avatar_color,
    createdAt: formatDateTime(row.created_at),
    lastLogin: row.last_login_at ? formatDateTime(row.last_login_at) : '-',
  }
}

export function toUserProfile(row, permissions) {
  return {
    ...toUserRecord(row),
    roles: [row.role_name],
    roleCodes: [row.role_code],
    permissions,
    bio: row.bio || '',
    location: row.location || '',
  }
}

export function toRoleRecord(row, permissions = []) {
  return {
    id: Number(row.id),
    name: row.name,
    code: row.code,
    description: row.description,
    color: row.color,
    status: row.status,
    memberCount: Number(row.member_count ?? 0),
    permissions,
    createdAt: formatDateTime(row.created_at),
  }
}

export function buildMenuTree(rows) {
  const nodes = new Map()
  for (const row of rows) {
    nodes.set(Number(row.id), {
      id: Number(row.id),
      parentId: row.parent_id == null ? 0 : Number(row.parent_id),
      title: row.title,
      name: row.name,
      path: row.path,
      icon: row.icon,
      type: row.type,
      permission: row.permission,
      sort: Number(row.sort),
      status: row.status,
      children: [],
    })
  }

  const roots = []
  for (const node of nodes.values()) {
    if (node.parentId && nodes.has(node.parentId)) {
      nodes.get(node.parentId).children.push(node)
    } else {
      roots.push(node)
    }
  }

  const sortNodes = (items) => {
    items.sort((a, b) => a.sort - b.sort || a.id - b.id)
    for (const item of items) {
      if (item.children.length) sortNodes(item.children)
      else delete item.children
    }
  }
  sortNodes(roots)
  return roots
}

export function buildPermissionTree(rows) {
  const nodes = new Map()
  for (const row of rows) {
    nodes.set(Number(row.id), {
      id: Number(row.id),
      parentId: row.parent_id == null ? null : Number(row.parent_id),
      key: row.code,
      title: row.title,
      sort: Number(row.sort),
      children: [],
    })
  }

  const roots = []
  for (const node of nodes.values()) {
    if (node.parentId && nodes.has(node.parentId)) {
      nodes.get(node.parentId).children.push(node)
    } else {
      roots.push(node)
    }
  }

  const mapNode = (node) => {
    const output = { key: node.key, title: node.title }
    if (node.children.length) {
      output.children = node.children
        .sort((a, b) => a.sort - b.sort || a.id - b.id)
        .map(mapNode)
    }
    return output
  }

  return roots.sort((a, b) => a.sort - b.sort || a.id - b.id).map(mapNode)
}

export function toMenuRecord(row) {
  return {
    id: Number(row.id),
    parentId: row.parent_id == null ? 0 : Number(row.parent_id),
    title: row.title,
    name: row.name,
    path: row.path,
    icon: row.icon,
    type: row.type,
    permission: row.permission,
    sort: Number(row.sort),
    status: row.status,
  }
}

export function toNotificationRecord(row) {
  return {
    id: Number(row.id),
    title: row.title,
    description: row.description,
    time: relativeTime(row.created_at),
    read: Boolean(row.is_read),
    type: row.type,
  }
}

export function toLoginLogRecord(row) {
  return {
    id: Number(row.id),
    username: row.username,
    ip: row.ip,
    location: row.location,
    browser: row.browser,
    os: row.os,
    status: row.status,
    message: row.message,
    createdAt: formatDateTime(row.created_at),
  }
}

export function toOperationLogRecord(row) {
  return {
    id: Number(row.id),
    operator: row.operator,
    module: row.module,
    action: row.action,
    method: row.method,
    path: row.path,
    ip: row.ip,
    duration: Number(row.duration),
    status: row.status,
    message: row.message || '',
    traceId: row.trace_id || '',
    errorStack: row.error_stack || '',
    createdAt: formatDateTime(row.created_at),
  }
}

export function toErrorLogRecord(row) {
  return {
    id: Number(row.id),
    traceId: row.trace_id || '',
    userId: row.user_id == null ? null : Number(row.user_id),
    username: row.username || '',
    method: row.method,
    path: row.path,
    statusCode: Number(row.status_code),
    businessCode: row.business_code == null ? null : Number(row.business_code),
    message: row.message || '',
    errorStack: row.error_stack || '',
    requestBody: row.request_body || '',
    ip: row.ip || '',
    createdAt: formatDateTime(row.created_at),
  }
}

export function toOrderRecord(row) {
  return {
    id: Number(row.id),
    orderNo: row.order_no,
    customer: row.customer,
    phone: row.phone,
    product: row.product,
    amount: Number(row.amount),
    status: row.status,
    payMethod: row.pay_method,
    channel: row.channel,
    createdAt: formatDateTime(row.created_at),
  }
}
