import type MockAdapter from 'axios-mock-adapter'
import dayjs from 'dayjs'
import type {
  MenuRecord,
  PermissionNode,
  RoleRecord,
  UserFormPayload,
  UserRecord,
} from '@/types'
import {
  avatarColors,
  menus,
  permissionTree,
  roles,
  users,
} from './db'
import {
  bodyOf,
  businessError,
  getAccount,
  ok,
  paginate,
  queryOf,
  unauthorized,
} from './helpers'

function maxId<T extends { id: number; children?: T[] }>(nodes: T[], initial = 0): number {
  return nodes.reduce((max, node) => {
    const childMax = node.children?.length ? maxId(node.children, max) : max
    return Math.max(max, node.id, childMax)
  }, initial)
}

function removeNode<T extends { id: number; children?: T[] }>(nodes: T[], id: number): boolean {
  const index = nodes.findIndex((item) => item.id === id)
  if (index > -1) {
    nodes.splice(index, 1)
    return true
  }
  return nodes.some((item) => item.children && removeNode(item.children, id))
}

function findNode<T extends { id: number; children?: T[] }>(nodes: T[], id: number): T | undefined {
  for (const node of nodes) {
    if (node.id === id) return node
    if (node.children) {
      const found = findNode(node.children, id)
      if (found) return found
    }
  }
  return undefined
}

export function registerSystemMocks(mock: MockAdapter): void {
  mock.onGet('/system/users').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const params = queryOf(config)
    const page = Number(params.page || 1)
    const pageSize = Number(params.pageSize || 10)
    const keyword = (params.keyword || '').toLowerCase()
    let list = [...users]

    if (keyword) {
      list = list.filter((item) =>
        [item.name, item.username, item.email, item.phone, item.department, item.role].some(
          (value) => value.toLowerCase().includes(keyword),
        ),
      )
    }
    if (params.status) list = list.filter((item) => item.status === params.status)
    if (params.roleCode) list = list.filter((item) => item.roleCode === params.roleCode)
    if (params.department) list = list.filter((item) => item.department === params.department)

    list.sort((a, b) => b.id - a.id)
    return ok(paginate(list, page, pageSize))
  })

  mock.onPost('/system/users/batch-delete').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const { ids } = bodyOf<{ ids: number[] }>(config)
    if (!ids?.length) return businessError('请选择需要删除的用户')
    if (ids.includes(1)) return businessError('系统超级管理员不可删除')
    const removed = ids.filter((id) => {
      const index = users.findIndex((user) => user.id === id)
      if (index > -1) {
        users.splice(index, 1)
        return true
      }
      return false
    })
    return ok({ count: removed.length }, `已删除 ${removed.length} 个用户`)
  })

  mock.onPost('/system/users').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const body = bodyOf<UserFormPayload>(config)
    if (!body.name || !body.username) return businessError('姓名与账号不能为空')
    if (users.some((user) => user.username === body.username)) {
      return businessError('该登录账号已存在，请更换')
    }
    const role = roles.find((item) => item.code === body.roleCode)
    const maxUserId = users.reduce((max, item) => Math.max(max, item.id), 0)
    const record: UserRecord = {
      id: maxUserId + 1,
      name: body.name,
      username: body.username,
      email: body.email,
      phone: body.phone,
      department: body.department,
      role: role?.name || '未分配角色',
      roleCode: body.roleCode,
      status: body.status || 'active',
      avatarColor: avatarColors[(maxUserId + 1) % avatarColors.length],
      createdAt: dayjs().format('YYYY-MM-DD HH:mm:ss'),
      lastLogin: '-',
    }
    users.unshift(record)
    return ok(record, '用户创建成功')
  })

  mock.onPost(/^\/system\/users\/\d+\/reset-password$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)\/reset-password$/)?.[1])
    if (!users.some((item) => item.id === id)) return businessError('用户不存在')
    return ok(null, '密码已重置为 Chat@123456')
  })

  mock.onPut(/^\/system\/users\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const index = users.findIndex((item) => item.id === id)
    if (index === -1) return businessError('用户不存在')
    const body = bodyOf<UserFormPayload>(config)
    if (users.some((item) => item.username === body.username && item.id !== id)) {
      return businessError('该登录账号已存在，请更换')
    }
    const role = roles.find((item) => item.code === body.roleCode)
    users[index] = {
      ...users[index],
      name: body.name,
      username: body.username,
      email: body.email,
      phone: body.phone,
      department: body.department,
      role: role?.name || users[index].role,
      roleCode: body.roleCode,
      status: body.status,
    }
    return ok(users[index], '用户信息已更新')
  })

  mock.onDelete(/^\/system\/users\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    if (id === 1) return businessError('系统超级管理员不可删除')
    const index = users.findIndex((item) => item.id === id)
    if (index === -1) return businessError('用户不存在')
    users.splice(index, 1)
    return ok(null, '用户已删除')
  })

  mock.onGet('/system/roles').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    return ok(roles)
  })

  mock.onGet('/system/permissions').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    return ok<PermissionNode[]>(permissionTree)
  })

  mock.onPost('/system/roles').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const body = bodyOf<Partial<RoleRecord>>(config)
    if (!body.name || !body.code) return businessError('角色名称与标识不能为空')
    if (roles.some((item) => item.code === body.code)) return businessError('角色标识已存在')
    const record: RoleRecord = {
      id: Math.max(...roles.map((item) => item.id)) + 1,
      name: body.name,
      code: body.code,
      description: body.description || '',
      color: body.color || avatarColors[roles.length % avatarColors.length],
      status: body.status || 'active',
      memberCount: 0,
      permissions: body.permissions || ['profile:view'],
      createdAt: dayjs().format('YYYY-MM-DD HH:mm:ss'),
    }
    roles.push(record)
    return ok(record, '角色创建成功')
  })

  mock.onPut(/^\/system\/roles\/\d+\/permissions$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)\/permissions$/)?.[1])
    const role = roles.find((item) => item.id === id)
    if (!role) return businessError('角色不存在')
    const { permissions } = bodyOf<{ permissions: string[] }>(config)
    role.permissions = permissions || []
    return ok(null, '角色权限已保存')
  })

  mock.onPut(/^\/system\/roles\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const index = roles.findIndex((item) => item.id === id)
    if (index === -1) return businessError('角色不存在')
    const body = bodyOf<Partial<RoleRecord>>(config)
    roles[index] = { ...roles[index], ...body, id }
    return ok(roles[index], '角色已更新')
  })

  mock.onDelete(/^\/system\/roles\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const index = roles.findIndex((item) => item.id === id)
    if (index === -1) return businessError('角色不存在')
    if (roles[index].code === 'admin') return businessError('超级管理员角色不可删除')
    if (roles[index].memberCount > 0) return businessError('该角色下仍有成员，暂不可删除')
    roles.splice(index, 1)
    return ok(null, '角色已删除')
  })

  mock.onGet('/system/menus').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    return ok(menus)
  })

  mock.onPost('/system/menus').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const body = bodyOf<Partial<MenuRecord>>(config)
    if (!body.title || !body.path) return businessError('菜单名称与路由地址不能为空')
    const id = maxId(menus) + 1
    const record: MenuRecord = {
      id,
      parentId: body.parentId || 0,
      title: body.title,
      name: body.name || `Menu${id}`,
      path: body.path,
      icon: body.icon || 'menu',
      type: body.type || 'menu',
      permission: body.permission || '',
      sort: body.sort || 1,
      status: body.status || 'active',
    }
    if (record.parentId === 0) {
      menus.push(record)
    } else {
      const parent = findNode(menus, record.parentId)
      if (!parent) return businessError('上级菜单不存在')
      parent.children = [...(parent.children || []), record]
    }
    return ok(record, '菜单创建成功')
  })

  mock.onPut(/^\/system\/menus\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const node = findNode(menus, id)
    if (!node) return businessError('菜单不存在')
    const body = bodyOf<Partial<MenuRecord>>(config)
    Object.assign(node, body, { id })
    return ok(node, '菜单已更新')
  })

  mock.onDelete(/^\/system\/menus\/\d+$/).reply((config) => {
    if (!getAccount(config)) return unauthorized()
    const id = Number(config.url?.match(/\/(\d+)$/)?.[1])
    const node = findNode(menus, id)
    if (!node) return businessError('菜单不存在')
    if (node.children?.length) return businessError('请先删除下级菜单')
    removeNode(menus, id)
    return ok(null, '菜单已删除')
  })
}
