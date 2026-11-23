import { http } from './request'
import type {
  MenuRecord,
  PageResult,
  PermissionNode,
  RoleRecord,
  UserFormPayload,
  UserQuery,
  UserRecord,
} from '@/types'

export function getUsersApi(params: UserQuery) {
  return http.get<PageResult<UserRecord>>('/system/users', params)
}

export function createUserApi(data: UserFormPayload) {
  return http.post<UserRecord>('/system/users', data)
}

export function updateUserApi(id: number, data: UserFormPayload) {
  return http.put<UserRecord>(`/system/users/${id}`, data)
}

export function deleteUserApi(id: number) {
  return http.delete<void>(`/system/users/${id}`)
}

export function batchDeleteUsersApi(ids: number[]) {
  return http.post<void>('/system/users/batch-delete', { ids })
}

export function resetUserPasswordApi(id: number) {
  return http.post<void>(`/system/users/${id}/reset-password`)
}

export function getRolesApi() {
  return http.get<RoleRecord[]>('/system/roles')
}

export function createRoleApi(data: Partial<RoleRecord>) {
  return http.post<RoleRecord>('/system/roles', data)
}

export function updateRoleApi(id: number, data: Partial<RoleRecord>) {
  return http.put<RoleRecord>(`/system/roles/${id}`, data)
}

export function deleteRoleApi(id: number) {
  return http.delete<void>(`/system/roles/${id}`)
}

export function updateRolePermissionsApi(id: number, permissions: string[]) {
  return http.put<void>(`/system/roles/${id}/permissions`, { permissions })
}

export function getPermissionTreeApi() {
  return http.get<PermissionNode[]>('/system/permissions')
}

export function getMenusApi() {
  return http.get<MenuRecord[]>('/system/menus')
}

export function createMenuApi(data: Partial<MenuRecord>) {
  return http.post<MenuRecord>('/system/menus', data)
}

export function updateMenuApi(id: number, data: Partial<MenuRecord>) {
  return http.put<MenuRecord>(`/system/menus/${id}`, data)
}

export function deleteMenuApi(id: number) {
  return http.delete<void>(`/system/menus/${id}`)
}
