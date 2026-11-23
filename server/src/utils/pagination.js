import { HttpError } from './http-error.js'

export function parsePagination(query) {
  const rawPage = Number.parseInt(String(query.page ?? '1'), 10)
  const rawPageSize = Number.parseInt(String(query.pageSize ?? '10'), 10)

  if (Number.isNaN(rawPage) || rawPage < 1) {
    throw new HttpError(400, 'page 必须是大于 0 的整数')
  }
  if (Number.isNaN(rawPageSize) || rawPageSize < 1) {
    throw new HttpError(400, 'pageSize 必须是大于 0 的整数')
  }

  const page = rawPage
  const pageSize = Math.min(rawPageSize, 100)
  return { page, pageSize, offset: (page - 1) * pageSize }
}

export function pageResult(list, total, page, pageSize) {
  return { list, total: Number(total), page, pageSize }
}

export function parseId(value, label = 'ID') {
  const id = Number.parseInt(String(value), 10)
  if (!Number.isInteger(id) || id <= 0) {
    throw new HttpError(400, `${label}格式不正确`)
  }
  return id
}
