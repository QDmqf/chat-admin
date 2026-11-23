import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { getProfileApi, loginApi, logoutApi, updateProfileApi } from '@/api/auth'
import type { LoginPayload, ProfileForm, UserProfile } from '@/types'
import { checkPermission } from '@/utils/permission'
import {
  getStorage,
  getToken,
  REFRESH_TOKEN_KEY,
  removeToken,
  setStorage,
  setToken,
  USER_KEY,
} from '@/utils/storage'

export const useUserStore = defineStore('user', () => {
  const token = ref(getToken())
  const refreshToken = ref(localStorage.getItem(REFRESH_TOKEN_KEY) || '')
  const profile = ref<UserProfile | null>(getStorage<UserProfile | null>(USER_KEY, null))
  const profileLoading = ref(false)

  const isLoggedIn = computed(() => Boolean(token.value))
  const permissions = computed(() => profile.value?.permissions ?? [])
  const displayName = computed(() => profile.value?.name || '未登录')
  const avatarColor = computed(() => profile.value?.avatarColor || '#6366f1')
  const roleNames = computed(() => profile.value?.roles || [])

  function hasPermission(required?: string): boolean {
    return checkPermission(permissions.value, required)
  }

  function persistProfile(value: UserProfile): void {
    profile.value = value
    setStorage(USER_KEY, value)
  }

  async function login(payload: LoginPayload): Promise<UserProfile> {
    const result = await loginApi(payload)
    token.value = result.token
    refreshToken.value = result.refreshToken
    setToken(result.token)
    localStorage.setItem(REFRESH_TOKEN_KEY, result.refreshToken)
    persistProfile(result.user)
    return result.user
  }

  async function fetchProfile(): Promise<UserProfile> {
    profileLoading.value = true
    try {
      const data = await getProfileApi()
      persistProfile(data)
      return data
    } finally {
      profileLoading.value = false
    }
  }

  async function updateProfile(payload: ProfileForm): Promise<UserProfile> {
    const data = await updateProfileApi(payload)
    persistProfile(data)
    return data
  }

  function resetState(): void {
    token.value = ''
    refreshToken.value = ''
    profile.value = null
    removeToken()
  }

  async function logout(): Promise<void> {
    try {
      await logoutApi()
    } catch {
      // 即便退出接口失败，本地登录态也需要清理
    } finally {
      resetState()
    }
  }

  return {
    token,
    refreshToken,
    profile,
    profileLoading,
    isLoggedIn,
    permissions,
    displayName,
    avatarColor,
    roleNames,
    hasPermission,
    login,
    fetchProfile,
    updateProfile,
    logout,
    resetState,
  }
})
