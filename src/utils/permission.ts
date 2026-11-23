export function checkPermission(owned: string[], required?: string): boolean {
  if (!required) return true
  if (owned.includes('*:*:*')) return true
  return owned.includes(required)
}
