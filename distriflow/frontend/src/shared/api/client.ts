import { notify } from '../feedback/notifications'
const baseUrl = import.meta.env.VITE_API_URL ?? '/api/v1'
let csrfToken = ''
export function setCsrfToken(token: string) { csrfToken = token }
export class ApiError extends Error { constructor(public status: number, message: string) { super(message) } }
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try { response = await fetch(`${baseUrl}${path}`, { ...init, credentials: 'include', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken, ...init.headers } }) }
  catch (error) { notify(init.method && init.method !== 'GET' ? 'Chưa xác định kết quả gửi. Hãy kiểm tra lại trước khi tiếp tục.' : 'Mất kết nối. Hãy tải lại dữ liệu.', 'error'); throw error }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = body?.error?.message ?? 'Không thực hiện được yêu cầu.'
    if (!(path === '/auth/me' && response.status === 401)) notify(message, 'error')
    throw new ApiError(response.status, message)
  }
  if (response.status === 204) return undefined as T
  try { return await response.json() as T }
  catch {
    const message = init.method && init.method !== 'GET'
      ? 'Chưa xác định kết quả gửi. Phản hồi máy chủ không hợp lệ; hãy kiểm tra lại trước khi tiếp tục.'
      : 'Phản hồi máy chủ không hợp lệ. Hãy tải lại dữ liệu.'
    notify(message, 'error')
    throw new Error(message)
  }
}
