import { api } from '../api/client'
export interface InboxItem { id: string; code: string; message: string; to: string; at: string; read: boolean }
export interface InboxPage { items: InboxItem[]; total: number; unread: number }
export function getInbox(page: number, size: number) {
  return api<InboxPage>(`/notifications?offset=${(page - 1) * size}&limit=${size}`, {}, { quiet: true })
}
export function readInbox(ids: string[] = [], all = false) {
  return api<void>('/notifications/read', { method: 'POST', body: JSON.stringify({ ids, all }) }, { quiet: true })
}
