import type { Task } from '../../shared/types/domain'
export function canAssign(task: Task) {
  return task.status === 'ready_for_handover' && !task.shipperAccepted && !task.arrivedAtWarehouse
}
export function assignmentUnavailable(task: Task) {
  if (task.shipperAccepted || task.arrivedAtWarehouse) return 'Shipper đã nhận nhiệm vụ hoặc đã đến kho'
  if (task.status !== 'ready_for_handover') return 'Phiếu không còn ở bước phân bổ'
  return ''
}
