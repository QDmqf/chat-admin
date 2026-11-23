import { ZodError } from 'zod'
import { HttpError } from './http-error.js'

export function parseSchema(schema, value) {
  try {
    return schema.parse(value)
  } catch (error) {
    if (error instanceof ZodError) {
      throw new HttpError(400, error.issues[0]?.message || '请求参数不正确')
    }
    throw error
  }
}

export function trimText(value) {
  return typeof value === 'string' ? value.trim() : value
}
