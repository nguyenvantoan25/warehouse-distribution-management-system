import type { Task, HandoverStatus } from '../../shared/types/domain'

export const statusGroups: { status: HandoverStatus; label: string; color: string }[] = [
  { status: 'ready_for_handover', label: 'Sẵn sàng bàn giao', color: '#087f8c' },
  { status: 'pending_confirmations', label: 'Chờ đủ xác nhận', color: '#d97706' },
  { status: 'handed_over', label: 'Đã xuất kho · Đang giao', color: '#2563eb' },
  { status: 'destination_arrived', label: 'Đã đến đại lý', color: '#0891b2' },
  { status: 'delivered', label: 'Chờ đại lý xác nhận', color: '#7c3aed' },
  { status: 'completed', label: 'Hoàn thành', color: '#059669' },
]
export function countStatuses(tasks: Task[]) {
  return statusGroups.map(group => ({ ...group, count: tasks.filter(task => task.status === group.status).length }))
}
export function warehouseAction(task: Task) {
  if (task.status === 'pending_confirmations') return { priority: 0, label: 'Kiểm tra xác nhận hai bên' }
  if (task.status !== 'ready_for_handover') return null
  if (!task.shipperId) return { priority: 1, label: 'Chưa phân công shipper' }
  if (!task.shipperAccepted) return { priority: 2, label: 'Chờ shipper nhận nhiệm vụ' }
  return { priority: 3, label: 'Theo dõi đối chiếu kiện' }
}
export function warehouseQueue(tasks: Task[]) {
  return tasks.flatMap(task => {
    const action = warehouseAction(task)
    return action ? [{ task, ...action }] : []
  }).sort((a, b) => a.priority - b.priority || a.task.code.localeCompare(b.task.code, 'vi', { numeric: true }))
}
