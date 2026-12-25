import type { Task } from '../../shared/types/domain'

export function canScanTask(task: Task | null) {
  return !!task && task.shipperAccepted && task.arrivedAtWarehouse && task.status === 'ready_for_handover'
}
export function scanIssue(value: string, task: Task | null) {
  const code = value.trim()
  if (!canScanTask(task)) return 'Cần nhận nhiệm vụ và đến kho trước khi quét.'
  if (!code || code.length > 80 || /[\u0000-\u001f\u007f]/.test(code)) return 'Mã kiện không hợp lệ (tối đa 80 ký tự).'
  if (!task!.packages.includes(code)) return 'Kiện không thuộc nhiệm vụ đang chọn.'
  if (task!.scannedCodes.includes(code)) return 'Kiện đã được đối chiếu. Tiến độ không thay đổi.'
  return ''
}
export function cameraError(error: unknown) {
  const name = error && typeof error === 'object' && 'name' in error ? String(error.name) : ''
  if (name === 'NotAllowedError' || name === 'SecurityError') return 'Chưa được cấp quyền camera. Cho phép camera trong trình duyệt hoặc nhập mã thủ công.'
  if (name === 'NotFoundError' || name === 'OverconstrainedError') return 'Không tìm thấy camera phù hợp. Bạn có thể nhập mã thủ công.'
  if (name === 'NotReadableError' || name === 'AbortError') return 'Camera đang bận hoặc không khởi động được. Đóng ứng dụng dùng camera rồi thử lại.'
  return 'Không mở được camera. Hãy thử lại hoặc nhập mã thủ công.'
}
