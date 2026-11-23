import { http } from './request'
import type {
  LoginPayload,
  LoginResult,
  NotificationItem,
  ProfileForm,
  UserProfile,
} from '@/types'

export function loginApi(data: LoginPayload) {
  return http.post<LoginResult>('/auth/login', data)
}

export function logoutApi() {
  return http.post<void>('/auth/logout')
}

export function getProfileApi() {
  return http.get<UserProfile>('/auth/profile')
}

export function updateProfileApi(data: ProfileForm) {
  return http.put<UserProfile>('/auth/profile', data)
}

export function changePasswordApi(data: { oldPassword: string; newPassword: string }) {
  return http.put<void>('/auth/password', data)
}

export function getNotificationsApi() {
  return http.get<NotificationItem[]>('/notifications')
}

export function markAllNotificationsReadApi() {
  return http.put<void>('/notifications/read-all')
}
