import dayjs from 'dayjs'

export function formatDateTime(value?: string | number | Date, template = 'YYYY-MM-DD HH:mm'): string {
  if (!value || value === '-') return '-'
  const parsed = dayjs(value)
  return parsed.isValid() ? parsed.format(template) : '-'
}

export function formatAmount(value: number, withSymbol = true): string {
  const formatted = value.toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
  return withSymbol ? `¥${formatted}` : formatted
}

export function formatNumber(value: number): string {
  return value.toLocaleString('zh-CN')
}

export function maskPhone(phone: string): string {
  return phone.replace(/^(\d{3})\d{4}(\d{4})$/, '$1****$2')
}

export function initials(name: string): string {
  if (!name) return '?'
  const trimmed = name.trim()
  if (/[\u4e00-\u9fa5]/.test(trimmed)) return trimmed.slice(-2)
  return trimmed
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

const ORDER_STATUS_MAP = {
  paid: { label: '已支付', color: 'success' },
  pending: { label: '待支付', color: 'warning' },
  refunding: { label: '退款中', color: 'processing' },
  closed: { label: '已关闭', color: 'default' },
} as const

export function getOrderStatus(status: keyof typeof ORDER_STATUS_MAP) {
  return ORDER_STATUS_MAP[status] ?? ORDER_STATUS_MAP.closed
}
