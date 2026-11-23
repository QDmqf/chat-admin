export interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}

export interface PageQuery {
  page?: number
  pageSize?: number
}

export interface PageResult<T> {
  list: T[]
  total: number
  page: number
  pageSize: number
}

export type UserStatus = 'active' | 'disabled'

export interface UserRecord {
  id: number
  name: string
  username: string
  email: string
  phone: string
  department: string
  role: string
  roleCode: string
  status: UserStatus
  avatarColor: string
  createdAt: string
  lastLogin: string
}

export interface UserProfile {
  id: number
  name: string
  username: string
  email: string
  phone: string
  department: string
  role: string
  roleCode: string
  roles: string[]
  roleCodes: string[]
  permissions: string[]
  status: UserStatus
  avatarColor: string
  bio?: string
  location?: string
  createdAt: string
  lastLogin: string
}

export interface LoginPayload {
  username: string
  password: string
  remember?: boolean
}

export interface LoginResult {
  token: string
  refreshToken: string
  expiresIn: number
  user: UserProfile
}

export interface UserQuery extends PageQuery {
  keyword?: string
  status?: UserStatus | ''
  roleCode?: string
  department?: string
}

export interface UserFormPayload {
  id?: number
  name: string
  username: string
  email: string
  phone: string
  department: string
  roleCode: string
  status: UserStatus
}

export interface RoleRecord {
  id: number
  name: string
  code: string
  description: string
  color: string
  status: UserStatus
  memberCount: number
  permissions: string[]
  createdAt: string
}

export interface MenuRecord {
  id: number
  parentId: number
  title: string
  name: string
  path: string
  icon: string
  type: 'directory' | 'menu' | 'button'
  permission: string
  sort: number
  status: UserStatus
  children?: MenuRecord[]
}

export interface PermissionNode {
  key: string
  title: string
  children?: PermissionNode[]
}

export type OrderStatus = 'paid' | 'pending' | 'refunding' | 'closed'
export type PayMethod = '微信支付' | '支付宝' | '银行卡' | '余额支付'

export interface OrderRecord {
  id: number
  orderNo: string
  customer: string
  phone: string
  product: string
  amount: number
  status: OrderStatus
  payMethod: PayMethod
  channel: string
  createdAt: string
}

export interface OrderQuery extends PageQuery {
  keyword?: string
  status?: OrderStatus | ''
}

export interface OrderStats {
  total: number
  totalAmount: number
  paid: number
  pending: number
  refunding: number
  today: number
}

export interface OrderFormPayload {
  customer: string
  phone: string
  product: string
  amount: number
  status: OrderStatus
  payMethod: PayMethod
  channel: string
}

export interface LoginLogRecord {
  id: number
  username: string
  ip: string
  location: string
  browser: string
  os: string
  status: 'success' | 'failed'
  message: string
  createdAt: string
}

export interface OperationLogRecord {
  id: number
  operator: string
  module: string
  action: string
  method: 'GET' | 'POST' | 'PUT' | 'DELETE'
  path: string
  ip: string
  duration: number
  status: 'success' | 'failed'
  createdAt: string
}

export interface LogQuery extends PageQuery {
  keyword?: string
  status?: string
}

export interface NotificationItem {
  id: number
  title: string
  description: string
  time: string
  read: boolean
  type: 'system' | 'order' | 'warning'
}

export interface ProfileForm {
  name: string
  email: string
  phone: string
  department: string
  bio: string
  location: string
}

export interface TabItem {
  title: string
  path: string
  name?: string
  affix?: boolean
}
