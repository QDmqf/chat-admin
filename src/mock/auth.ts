import type MockAdapter from 'axios-mock-adapter'
import type { LoginPayload, ProfileForm } from '@/types'
import { buildProfile, mockAccounts, notifications, profileMeta, users } from './db'
import { bodyOf, businessError, getAccount, ok, unauthorized } from './helpers'

export function registerAuthMocks(mock: MockAdapter): void {
  mock.onPost('/auth/login').reply((config) => {
    const body = bodyOf<LoginPayload>(config)
    const account = mockAccounts.find(
      (item) => item.username === body.username?.trim() && item.password === body.password,
    )

    if (!account) {
      return businessError('账号或密码错误，请检查后重试')
    }

    const profile = buildProfile(account.userId, account.roleCode)
    if (!profile) return businessError('账号信息异常，请联系管理员')

    return ok({
      token: account.token,
      refreshToken: account.refreshToken,
      expiresIn: 7200,
      user: profile,
    })
  })

  mock.onGet('/auth/profile').reply((config) => {
    const account = getAccount(config)
    if (!account) return unauthorized()
    const profile = buildProfile(account.userId, account.roleCode)
    return profile ? ok(profile) : unauthorized()
  })

  mock.onPut('/auth/profile').reply((config) => {
    const account = getAccount(config)
    if (!account) return unauthorized()
    const body = bodyOf<ProfileForm>(config)
    const user = users.find((item) => item.id === account.userId)
    if (!user) return businessError('用户不存在')

    user.name = body.name || user.name
    user.email = body.email || user.email
    user.phone = body.phone || user.phone
    user.department = body.department || user.department
    profileMeta[account.userId] = {
      bio: body.bio,
      location: body.location,
    }
    const profile = buildProfile(account.userId, account.roleCode)
    if (!profile) return businessError('更新失败')
    return ok(profile, '个人资料已更新')
  })

  mock.onPut('/auth/password').reply((config) => {
    const account = getAccount(config)
    if (!account) return unauthorized()
    const body = bodyOf<{ oldPassword: string; newPassword: string }>(config)
    if (body.oldPassword !== account.password) {
      return businessError('原密码不正确')
    }
    if (!body.newPassword || body.newPassword.length < 6) {
      return businessError('新密码至少需要 6 位')
    }
    account.password = body.newPassword
    return ok(null, '密码修改成功，请牢记新密码')
  })

  mock.onPost('/auth/logout').reply(() => ok(null, '已安全退出'))

  mock.onGet('/notifications').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    return ok(notifications)
  })

  mock.onPut('/notifications/read-all').reply((config) => {
    if (!getAccount(config)) return unauthorized()
    notifications.forEach((item) => {
      item.read = true
    })
    return ok(null)
  })
}
