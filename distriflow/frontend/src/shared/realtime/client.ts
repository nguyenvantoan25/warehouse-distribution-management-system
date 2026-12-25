import { reactive } from 'vue'
import { api, apiEndpoint, ApiError } from '../api/client'
import { notify } from '../feedback/notifications'

export type Topic = 'catalog' | 'inbound' | 'outbound' | 'inventory' | 'tasks' | 'shippers' | 'accounts'
export const liveState = reactive({ status: 'stopped' as 'stopped' | 'connecting' | 'connected' | 'reconnecting' | 'paused', pending: 0, writing: 0 })
const listeners = new Set<(topics: Topic[]) => void>()
export function subscribeChanges(listener: (topics: Topic[]) => void) { listeners.add(listener); return () => listeners.delete(listener) }
export function publishChanges(topics: Topic[]) { listeners.forEach(listener => listener(topics)) }
let stop: (() => void) | undefined
let ownWriteAt = 0
export function markLocalWrite() { ownWriteAt = Date.now() }
export function stopRealtime() { stop?.(); stop = undefined; ownWriteAt = 0; liveState.status = 'stopped' }

export function startRealtime(onSessionEnded: () => void) {
  stopRealtime()
  let source: EventSource | WebSocket | undefined
  let timer: ReturnType<typeof setTimeout> | undefined
  let watchdog: ReturnType<typeof setTimeout> | undefined
  let stopped = false, checking = false, attempt = 0, socketFailures = 0
  const lastNotice = new Map<string, number>()
  function close() {
    const previous = source; source = undefined
    clearTimeout(timer); clearTimeout(watchdog); previous?.close()
  }
  function reconnect() {
    if (stopped) return
    close()
    if (document.hidden || !navigator.onLine) { liveState.status = 'paused'; return }
    liveState.status = 'reconnecting'
    timer = setTimeout(connect, Math.min(30000, 1000 * 2 ** Math.min(attempt++, 5)))
  }
  function ended() {
    if (stopped) return
    stopped = true; close(); liveState.status = 'stopped'; onSessionEnded()
  }
  async function failed(current: EventSource | WebSocket, socket = false) {
    if (stopped || source !== current || checking) return
    if (socket) socketFailures++
    liveState.status = 'reconnecting'; checking = true
    try { await api('/auth/me', {}, { quiet: true }) }
    catch (error) {
      if (source === current && error instanceof ApiError && [401, 403].includes(error.status)) { ended(); return }
    } finally { checking = false }
    if (source === current) reconnect()
  }
  function received(current: EventSource | WebSocket, raw: string, changed: boolean) {
    if (stopped || source !== current) return
    let topics: Topic[]
    try {
      const data = JSON.parse(raw)
      const allowed: Topic[] = ['catalog', 'inbound', 'outbound', 'inventory', 'tasks', 'shippers', 'accounts']
      if (!Array.isArray(data.topics)) throw new Error('Invalid topics')
      topics = data.topics.filter((value: Topic) => allowed.includes(value))
    } catch { reconnect(); return }
    liveState.status = 'connected'; attempt = 0
    publishChanges(topics) // Reconcile missed changes after every connection gap.
    if (changed && Date.now() - ownWriteAt > 6000) {
      const topic = topics.find(t => ['inbound', 'outbound', 'tasks'].includes(t))
      if (topic && Date.now() - (lastNotice.get(topic) ?? 0) > 15000) {
        lastNotice.set(topic, Date.now())
        const labels = { inbound: 'Phiếu nhập', outbound: 'Phiếu xuất', tasks: 'Nhiệm vụ bàn giao' }
        notify(`${labels[topic as keyof typeof labels]} có thay đổi từ máy chủ.`, 'info', { read: true })
      }
    }
  }
  function connect() {
    if (stopped || document.hidden || !navigator.onLine) return
    close(); liveState.status = 'connecting'
    if (typeof WebSocket !== 'undefined' && socketFailures < 2) {
      try {
        const url = new URL(apiEndpoint('/realtime/ws'), window.location.href)
        url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
        const current = new WebSocket(url.toString())
        source = current
        const heartbeat = () => {
          clearTimeout(watchdog)
          watchdog = setTimeout(() => { void failed(current, true) }, 15000)
        }
        heartbeat()
        current.onmessage = event => {
          if (stopped || source !== current) return
          heartbeat()
          try {
            const data = JSON.parse(event.data)
            if (data.type === 'ready' || data.type === 'change') {
              socketFailures = 0; received(current, event.data, data.type === 'change')
            } else if (data.type === 'session-ended') ended()
            else if (data.type === 'unavailable') reconnect()
            else if (data.type !== 'heartbeat') { void failed(current, true) }
          } catch { void failed(current, true) }
        }
        current.onclose = () => { void failed(current, true) }
        current.onerror = () => { void failed(current, true) }
        return
      } catch { socketFailures = 2 }
    }
    // Keep a one-way transport when a proxy/browser blocks WebSocket upgrades.
    const current = new EventSource(apiEndpoint('/realtime/events'), { withCredentials: true })
    source = current
    current.addEventListener('ready', event => received(current, (event as MessageEvent).data, false))
    current.addEventListener('change', event => received(current, (event as MessageEvent).data, true))
    current.addEventListener('session-ended', () => { if (source === current) ended() })
    current.addEventListener('unavailable', () => { if (source === current) reconnect() })
    current.addEventListener('reconnect', () => { if (source === current) reconnect() })
    current.onerror = () => { void failed(current) }
  }
  function visibility() {
    if (document.hidden || !navigator.onLine) { close(); liveState.status = 'paused' }
    else connect()
  }
  document.addEventListener('visibilitychange', visibility)
  window.addEventListener('online', visibility)
  window.addEventListener('offline', visibility)
  stop = () => {
    stopped = true; close()
    document.removeEventListener('visibilitychange', visibility)
    window.removeEventListener('online', visibility)
    window.removeEventListener('offline', visibility)
  }
  visibility()
}
