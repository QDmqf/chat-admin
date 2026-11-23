import { http } from './request'
import type { LoginLogRecord, LogQuery, OperationLogRecord, PageResult } from '@/types'

export function getLoginLogsApi(params: LogQuery) {
  return http.get<PageResult<LoginLogRecord>>('/monitor/login-logs', params)
}

export function getOperationLogsApi(params: LogQuery) {
  return http.get<PageResult<OperationLogRecord>>('/monitor/operation-logs', params)
}
