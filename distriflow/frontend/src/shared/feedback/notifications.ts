import { reactive, ref, watch } from 'vue'
export type NoticeTone = 'success' | 'error' | 'warning' | 'info'
export interface Notification { id: number; message: string; tone: NoticeTone; at: number; read: boolean; visible: boolean }
export const notifications = reactive<Notification[]>([])
let serial = 0
const timers = new Map<number, ReturnType<typeof setTimeout>>()
export function dismissNotice(id: number) {
  const item = notifications.find(n => n.id === id)
  if (item) item.visible = false
  const timer = timers.get(id); if (timer) clearTimeout(timer)
  timers.delete(id)
}
export function clearNotices() { timers.forEach(clearTimeout); timers.clear(); notifications.splice(0) }
export function notify(message: string, tone: NoticeTone = 'info', options: { read?: boolean } = {}) {
  if (!message.trim()) return
  const last = notifications[0]
  if (last?.message === message && Date.now() - last.at < 2000) return last.id
  if (last?.message === 'Đã ghi nhận thao tác.' && message.startsWith('Đã') && Date.now() - last.at < 3000) {
    last.message = message; last.tone = tone; return last.id
  }
  const item: Notification = { id: ++serial, message, tone, at: Date.now(), read: options.read ?? false, visible: true }
  notifications.unshift(item)
  while (notifications.length > 30) {
    const removed = notifications[notifications.length - 1]
    if (removed) dismissNotice(removed.id)
    notifications.pop()
  }
  notifications.filter(n => n.visible).slice(4).forEach(n => dismissNotice(n.id))
  timers.set(item.id, setTimeout(() => dismissNotice(item.id), tone === 'error' ? 12000 : 6000))
  return item.id
}

/** Subscribe a local notice ref; API errors are reported centrally, local validation uses warning by default. */
export function useNotice(tone: NoticeTone = 'info') {
  const message = ref('')
  watch(message, value => {
    if (!value || /^Đang /.test(value)) return
    notify(value, tone === 'error' ? 'error' : /chưa xác định|chưa đồng bộ|thất bại|0 phiếu/i.test(value) ? 'warning' : /^Đã/.test(value) ? 'success' : /^(Không|Chưa|Lỗi)/.test(value) ? 'warning' : tone)
  })
  return message
}
