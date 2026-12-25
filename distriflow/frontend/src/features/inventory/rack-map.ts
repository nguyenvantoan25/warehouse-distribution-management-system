import type { RackLocation } from './rack-api'

export const rackStatusLabels = {
  unconfigured: 'Chưa khai báo', empty: 'Chưa ghi nhận hàng', occupied: 'Có hàng',
  reserved: 'Có hàng đã giữ', unavailable: 'Có hàng không khả dụng',
}
export function coordinateKey(row: number, level: number, column: number) {
  return `${row}:${level}:${column}`
}

// Read-only presentation of the existing 5-grade warehouse policy.
export function levelPolicy(level: number) {
  const grade = 6 - level
  return { grade, capacity: 1 }
}
export function locationLoad(location: RackLocation | undefined, level: number) {
  const capacity = levelPolicy(level).capacity
  if (!location || location.items.some(item => item.unit.toLocaleLowerCase('vi') !== 'thùng')) {
    return { quantity: null, capacity, percent: null }
  }
  const quantity = location.items.reduce((sum, item) => sum + item.onHand, 0)
  return { quantity, capacity, percent: Math.round(quantity / capacity * 100) }
}
export function suggestedCode(row: number, level: number, column: number) {
  return `K${String(row).padStart(2, '0')}-T${String(level).padStart(2, '0')}-C${String(column).padStart(3, '0')}`
}
export function matchesRack(location: RackLocation | undefined, search: string, status: string) {
  if (status && (location?.status ?? 'unconfigured') !== status) return false
  if (!search.trim()) return true
  return !!location && [location.code, location.carton?.code ?? '', location.assignedSku?.code ?? '', location.assignedSku?.name ?? '', ...location.items.flatMap(i => [i.skuCode, i.skuName, i.ownerName])]
    .join(' ').toLocaleLowerCase('vi').includes(search.trim().toLocaleLowerCase('vi'))
}
