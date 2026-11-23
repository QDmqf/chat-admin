import dayjs from 'dayjs'
import type {
  LoginLogRecord,
  MenuRecord,
  NotificationItem,
  OperationLogRecord,
  OrderRecord,
  PermissionNode,
  RoleRecord,
  UserProfile,
  UserRecord,
} from '@/types'

const now = dayjs()

const avatarColors = [
  '#6366f1',
  '#0ea5e9',
  '#14b8a6',
  '#f59e0b',
  '#ec4899',
  '#8b5cf6',
  '#22c55e',
  '#f97316',
]

function at(daysAgo: number, hour = 10, minute = 0): string {
  return now.subtract(daysAgo, 'day').hour(hour).minute(minute).second(0).format('YYYY-MM-DD HH:mm:ss')
}

function minutesAgo(minutes: number): string {
  return now.subtract(minutes, 'minute').format('YYYY-MM-DD HH:mm:ss')
}

export const permissionTree: PermissionNode[] = [
  {
    key: 'system',
    title: '系统管理',
    children: [
      {
        key: 'system:user:list',
        title: '用户管理',
        children: [
          { key: 'system:user:add', title: '新增用户' },
          { key: 'system:user:edit', title: '编辑用户' },
          { key: 'system:user:delete', title: '删除用户' },
        ],
      },
      { key: 'system:role:list', title: '角色管理' },
      { key: 'system:menu:list', title: '菜单管理' },
    ],
  },
  {
    key: 'business',
    title: '业务管理',
    children: [
      { key: 'business:order:list', title: '订单管理' },
      { key: 'business:order:add', title: '新增订单' },
      { key: 'business:order:edit', title: '编辑订单' },
      { key: 'business:order:delete', title: '删除订单' },
      { key: 'business:order:export', title: '导出订单' },
    ],
  },
  {
    key: 'monitor',
    title: '系统监控',
    children: [
      { key: 'monitor:log:list', title: '日志查看' },
      { key: 'monitor:log:export', title: '导出日志' },
    ],
  },
  { key: 'profile:view', title: '个人中心' },
]

export function flattenPermissionKeys(nodes: PermissionNode[] = permissionTree): string[] {
  return nodes.flatMap((node) =>
    node.children?.length ? flattenPermissionKeys(node.children) : [node.key],
  )
}

export const allPermissionKeys = flattenPermissionKeys()

const roleSeed: Array<Omit<RoleRecord, 'memberCount' | 'createdAt'>> = [
  {
    id: 1,
    name: '超级管理员',
    code: 'admin',
    description: '拥有平台全部功能与数据权限，可管理账号、角色与系统配置。',
    color: '#6366f1',
    status: 'active',
    permissions: allPermissionKeys,
  },
  {
    id: 2,
    name: '运营管理员',
    code: 'operator',
    description: '负责日常运营、订单跟进与业务数据处理。',
    color: '#0ea5e9',
    status: 'active',
    permissions: [
      'business:order:list',
      'business:order:add',
      'business:order:edit',
      'business:order:delete',
      'business:order:export',
      'monitor:log:list',
      'profile:view',
    ],
  },
  {
    id: 3,
    name: '客服主管',
    code: 'service',
    description: '查看用户资料与基础数据，协助日常业务协同。',
    color: '#14b8a6',
    status: 'active',
    permissions: ['system:user:list', 'profile:view'],
  },
  {
    id: 4,
    name: '财务专员',
    code: 'finance',
    description: '查看订单流水、处理退款与导出财务对账单。',
    color: '#f59e0b',
    status: 'active',
    permissions: ['business:order:list', 'business:order:export', 'profile:view'],
  },
  {
    id: 5,
    name: '只读访客',
    code: 'guest',
    description: '仅可浏览业务数据，不具备任何写操作权限。',
    color: '#94a3b8',
    status: 'disabled',
    permissions: ['profile:view'],
  },
]

export const roles: RoleRecord[] = roleSeed.map((role, index) => ({
  ...role,
  memberCount: [2, 9, 5, 3, 5][index],
  createdAt: at(360 - index * 40, 9, 30),
}))

const userSeed = [
  ['林晓梦', 'linxiaomeng', '技术中心', 'admin', 0],
  ['陈子昂', 'chenziang', '客户成功部', 'service', 1],
  ['苏晚晴', 'suwanqing', '市场运营部', 'operator', 0],
  ['周予安', 'zhouyuan', '产品设计部', 'operator', 0],
  ['沈亦舟', 'shenyizhou', '技术中心', 'admin', 0],
  ['顾清和', 'guqinghe', '财务部', 'finance', 0],
  ['许知夏', 'xuzhixia', '客户成功部', 'service', 2],
  ['江临风', 'jianglinfeng', '市场运营部', 'operator', 3],
  ['温书言', 'wenshuyan', '产品设计部', 'guest', 0],
  ['陆星野', 'luxingye', '技术中心', 'operator', 1],
  ['白露', 'bailu', '人力资源部', 'guest', 0],
  ['宋辞', 'songci', '客户成功部', 'service', 0],
  ['程亦然', 'chengyiran', '市场运营部', 'operator', 8],
  ['夏栀', 'xiazhi', '产品设计部', 'guest', 0],
  ['韩清越', 'hanqingyue', '技术中心', 'operator', 0],
  ['叶南乔', 'yenanqiao', '财务部', 'finance', 0],
  ['唐屿', 'tangyu', '客户成功部', 'service', 4],
  ['黎歌', 'lige', '市场运营部', 'operator', 0],
  ['傅云深', 'fuyunshen', '技术中心', 'operator', 0],
  ['余笙', 'yusheng', '人力资源部', 'guest', 0],
  ['赵景行', 'zhaojingxing', '产品设计部', 'operator', 0],
  ['梁思予', 'liangsiyu', '客户成功部', 'service', 1],
  ['方既明', 'fangjiming', '财务部', 'finance', 0],
  ['唯安', 'weian', '市场运营部', 'guest', 6],
] as const

const roleNameByCode: Record<string, string> = Object.fromEntries(
  roles.map((role) => [role.code, role.name]),
)

export const users: UserRecord[] = userSeed.map(([name, username, department, roleCode, absent], index) => {
  const id = index + 1
  return {
    id,
    name,
    username,
    email: `${username}@chatadmin.cn`,
    phone: `138${String(12000000 + id * 1739).padStart(8, '0')}`,
    department,
    role: roleNameByCode[roleCode],
    roleCode,
    status: absent > 0 && index % 4 === 0 ? 'disabled' : 'active',
    avatarColor: avatarColors[index % avatarColors.length],
    createdAt: at(400 - index * 9, 9, (index * 7) % 60),
    lastLogin: index === 0 ? minutesAgo(2) : at((index % 6) + 1, 8 + (index % 10), (index * 11) % 60),
  }
})

export const menus: MenuRecord[] = [
  {
    id: 3,
    parentId: 0,
    title: '系统管理',
    name: 'System',
    path: '/system',
    icon: 'setting',
    type: 'directory',
    permission: '',
    sort: 1,
    status: 'active',
    children: [
      {
        id: 31,
        parentId: 3,
        title: '用户管理',
        name: 'SystemUsers',
        path: '/system/users',
        icon: 'team',
        type: 'menu',
        permission: 'system:user:list',
        sort: 1,
        status: 'active',
      },
      {
        id: 32,
        parentId: 3,
        title: '角色管理',
        name: 'SystemRoles',
        path: '/system/roles',
        icon: 'safety',
        type: 'menu',
        permission: 'system:role:list',
        sort: 2,
        status: 'active',
      },
      {
        id: 33,
        parentId: 3,
        title: '菜单管理',
        name: 'SystemMenus',
        path: '/system/menus',
        icon: 'menu',
        type: 'menu',
        permission: 'system:menu:list',
        sort: 3,
        status: 'active',
      },
    ],
  },
  {
    id: 4,
    parentId: 0,
    title: '业务管理',
    name: 'Business',
    path: '/business',
    icon: 'shopping',
    type: 'directory',
    permission: '',
    sort: 2,
    status: 'active',
    children: [
      {
        id: 41,
        parentId: 4,
        title: '订单管理',
        name: 'BusinessOrders',
        path: '/business/orders',
        icon: 'file-text',
        type: 'menu',
        permission: 'business:order:list',
        sort: 1,
        status: 'active',
      },
    ],
  },
  {
    id: 5,
    parentId: 0,
    title: '系统监控',
    name: 'Monitor',
    path: '/monitor',
    icon: 'monitor',
    type: 'directory',
    permission: '',
    sort: 3,
    status: 'active',
    children: [
      {
        id: 51,
        parentId: 5,
        title: '登录日志',
        name: 'MonitorLoginLogs',
        path: '/monitor/login-logs',
        icon: 'login',
        type: 'menu',
        permission: 'monitor:log:list',
        sort: 1,
        status: 'active',
      },
      {
        id: 52,
        parentId: 5,
        title: '操作日志',
        name: 'MonitorOperationLogs',
        path: '/monitor/operation-logs',
        icon: 'history',
        type: 'menu',
        permission: 'monitor:log:list',
        sort: 2,
        status: 'active',
      },
    ],
  },
]

const orderCustomers = [
  ['张明远', '13910248831'],
  ['李思嘉', '13788102645'],
  ['王皓然', '15822067419'],
  ['刘雨桐', '13677520987'],
  ['陈奕辰', '18810293847'],
  ['杨欣然', '13955781230'],
  ['赵可欣', '18610293847'],
  ['黄一鸣', '13522146789'],
  ['周舒宁', '18876543210'],
  ['吴哲言', '13710293846'],
  ['徐慕青', '15987654321'],
  ['孙致远', '13866779900'],
] as const

const products = [
  ['企业版 · 年度套餐', 12999],
  ['专业版 · 月度套餐', 899],
  ['智能坐席扩容包', 1599],
  ['AI 质检增值服务', 3299],
  ['私有化部署服务', 26800],
  ['智能客服机器人包', 4599],
] as const

const orderStatuses = ['paid', 'pending', 'refunding', 'closed'] as const
const payMethods = ['微信支付', '支付宝', '银行卡', '余额支付'] as const
const channels = ['官网自助', '销售直签', '代理商', '小程序'] as const

export const orders: OrderRecord[] = Array.from({ length: 48 }, (_, index) => {
  const customer = orderCustomers[index % orderCustomers.length]
  const product = products[index % products.length]
  const dayOffset = Math.floor(index / 7)
  const orderDay = now.subtract(dayOffset, 'day')
  return {
    id: 1001 + index,
    orderNo: `CA${orderDay.format('YYYYMMDD')}${String(1001 + index).padStart(4, '0')}`,
    customer: customer[0],
    phone: customer[1],
    product: product[0],
    amount: product[1] + (index % 5) * 100,
    status: orderStatuses[index % orderStatuses.length],
    payMethod: payMethods[index % payMethods.length],
    channel: channels[index % channels.length],
    createdAt: orderDay.hour(9 + (index % 11)).minute((index * 13) % 60).format('YYYY-MM-DD HH:mm:ss'),
  }
})

const browserList = ['Chrome 131', 'Safari 18', 'Edge 131', 'Firefox 133']
const osList = ['macOS 15', 'Windows 11', 'iOS 18', 'Android 15']
const locationList = ['上海 · 浦东', '北京 · 朝阳', '深圳 · 南山', '杭州 · 西湖', '广州 · 天河']

export const loginLogs: LoginLogRecord[] = Array.from({ length: 32 }, (_, index) => {
  const failed = index % 9 === 0
  return {
    id: 3001 + index,
    username: index % 5 === 0 ? 'operator' : 'admin',
    ip: `10.24.${(index * 7) % 255}.${(index * 19) % 255}`,
    location: locationList[index % locationList.length],
    browser: browserList[index % browserList.length],
    os: osList[index % osList.length],
    status: failed ? 'failed' : 'success',
    message: failed ? '密码错误，请重试' : '登录成功',
    createdAt: minutesAgo(index * 37 + 4),
  }
})

const operationSeed = [
  ['用户管理', '新增用户', 'POST', '/api/system/users'],
  ['用户管理', '编辑用户', 'PUT', '/api/system/users'],
  ['角色管理', '分配权限', 'PUT', '/api/system/roles'],
  ['订单管理', '新增订单', 'POST', '/api/business/orders'],
  ['订单管理', '编辑订单', 'PUT', '/api/business/orders'],
  ['订单管理', '删除订单', 'DELETE', '/api/business/orders'],
  ['订单管理', '导出订单', 'GET', '/api/business/orders/export'],
  ['登录日志', '查询日志', 'GET', '/api/monitor/login-logs'],
  ['菜单管理', '修改菜单', 'PUT', '/api/system/menus'],
] as const

export const operationLogs: OperationLogRecord[] = Array.from({ length: 36 }, (_, index) => {
  const item = operationSeed[index % operationSeed.length]
  return {
    id: 4001 + index,
    operator: index % 4 === 0 ? '陈子昂' : '林晓梦',
    module: item[0],
    action: item[1],
    method: item[2],
    path: item[3],
    ip: `10.24.${(index * 11) % 255}.${(index * 23) % 255}`,
    duration: 38 + ((index * 37) % 420),
    status: index % 13 === 0 ? 'failed' : 'success',
    createdAt: minutesAgo(index * 41 + 9),
  }
})

export const notifications: NotificationItem[] = [
  {
    id: 1,
    title: '新的企业版订单',
    description: '张明远提交了企业版年度套餐订单，金额 ¥12,999.00',
    time: '5 分钟前',
    read: false,
    type: 'order',
  },
  {
    id: 2,
    title: '待支付订单提醒',
    description: '有 12 个订单等待客户支付，请及时跟进。',
    time: '12 分钟前',
    read: false,
    type: 'order',
  },
  {
    id: 3,
    title: '系统版本更新',
    description: 'ChatAdmin v3.8.0 已发布，管理体验与数据安全能力全面升级。',
    time: '1 小时前',
    read: false,
    type: 'system',
  },
  {
    id: 4,
    title: '账号安全提醒',
    description: '检测到一次来自新设备的登录，如非本人操作请及时修改密码。',
    time: '昨天 18:32',
    read: true,
    type: 'warning',
  },
]

export const profileMeta: Record<number, { bio?: string; location?: string }> = {}

export const mockAccounts = [
  {
    username: 'admin',
    password: 'admin123',
    token: 'mock-admin-token',
    refreshToken: 'mock-admin-refresh-token',
    userId: 1,
    roleCode: 'admin',
  },
  {
    username: 'operator',
    password: 'operator123',
    token: 'mock-operator-token',
    refreshToken: 'mock-operator-refresh-token',
    userId: 3,
    roleCode: 'operator',
  },
]

export function findAccountByToken(token: string) {
  return mockAccounts.find((account) => account.token === token)
}

export function buildProfile(userId: number, roleCode: string): UserProfile | null {
  const user = users.find((item) => item.id === userId)
  if (!user) return null
  const role = roles.find((item) => item.code === roleCode)
  const isAdmin = roleCode === 'admin'
  return {
    id: user.id,
    name: user.name,
    username: user.username,
    email: user.email,
    phone: user.phone,
    department: user.department,
    role: role?.name || user.role,
    roleCode,
    roles: [role?.name || user.role],
    roleCodes: [roleCode],
    permissions: isAdmin ? ['*:*:*'] : role?.permissions || ['profile:view'],
    status: user.status,
    avatarColor: user.avatarColor,
    bio:
      profileMeta[userId]?.bio ??
      (isAdmin
        ? '专注于客户体验与智能服务运营，让每一次沟通更有温度。'
        : '客户成功部客服，负责企业客户的日常服务与满意度提升。'),
    location: profileMeta[userId]?.location ?? '上海 · 徐汇',
    createdAt: user.createdAt,
    lastLogin: user.lastLogin,
  }
}

export { avatarColors }
