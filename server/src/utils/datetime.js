import dayjs from 'dayjs'

export function formatDateTime(value) {
  if (!value) return null
  if (typeof value === 'string') {
    if (value === '-') return '-'
    // mysql2 dateStrings 已经返回 YYYY-MM-DD HH:mm:ss，保留原格式即可
    if (/^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}/.test(value)) {
      return value.replace('T', ' ').slice(0, 19)
    }
  }
  const parsed = dayjs(value)
  return parsed.isValid() ? parsed.format('YYYY-MM-DD HH:mm:ss') : null
}

export function relativeTime(value) {
  const target = dayjs(value)
  if (!target.isValid()) return '刚刚'

  const minutes = dayjs().diff(target, 'minute')
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes} 分钟前`

  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} 小时前`

  const yesterday = dayjs().subtract(1, 'day')
  if (target.isSame(yesterday, 'day')) return `昨天 ${target.format('HH:mm')}`

  return target.format('YYYY-MM-DD')
}
