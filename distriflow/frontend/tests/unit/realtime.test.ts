import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { effectScope } from 'vue'
import { liveState, publishChanges, startRealtime, stopRealtime, subscribeChanges } from '../../src/shared/realtime/client'
import { useLiveRefresh } from '../../src/shared/realtime/useLiveRefresh'
import { clearNotices, notifications } from '../../src/shared/feedback/notifications'

class FakeSource {
  static instances: FakeSource[] = []
  handlers = new Map<string, ((event: unknown) => void)[]>()
  closed = false
  onerror?: () => void
  constructor(public url: string, public options: unknown) { FakeSource.instances.push(this) }
  addEventListener(name: string, handler: (event: unknown) => void) { this.handlers.set(name, [...this.handlers.get(name) ?? [], handler]) }
  close() { this.closed = true }
  emit(name: string, payload = {}) { this.handlers.get(name)?.forEach(handler => handler({ data: JSON.stringify(payload) })) }
}
class FakeSocket {
  static instances: FakeSocket[] = []
  onmessage?: (event: { data: string }) => void
  onerror?: () => void
  onclose?: () => void
  closed = false
  constructor(public url: string) { FakeSocket.instances.push(this) }
  close() { this.closed = true }
  emit(type: string, topics: string[] = []) { this.onmessage?.({ data: JSON.stringify({ type, topics }) }) }
}
function sockets() {
  FakeSocket.instances = []
  vi.stubGlobal('WebSocket', FakeSocket)
  vi.stubGlobal('window', { location: { href: 'https://warehouse.example/admin/inventory' }, addEventListener: vi.fn(), removeEventListener: vi.fn() })
}
const scopes: ReturnType<typeof effectScope>[] = []
let hidden = false
beforeEach(() => {
  vi.useFakeTimers()
  hidden = false; FakeSource.instances = []
  vi.stubGlobal('document', { get hidden() { return hidden }, addEventListener: vi.fn(), removeEventListener: vi.fn() })
  vi.stubGlobal('window', { addEventListener: vi.fn(), removeEventListener: vi.fn() })
  vi.stubGlobal('navigator', { onLine: true })
  vi.stubGlobal('EventSource', FakeSource)
  vi.stubGlobal('WebSocket', undefined)
})
afterEach(() => {
  scopes.splice(0).forEach(scope => scope.stop())
  stopRealtime(); clearNotices(); liveState.writing = 0
  vi.unstubAllGlobals(); vi.useRealTimers()
})

it('opens a credentialed stream without credentials in its URL and refreshes on handshake', () => {
  const listener = vi.fn(); const unsubscribe = subscribeChanges(listener)
  startRealtime(vi.fn())
  const source = FakeSource.instances[0]
  expect(source.url).toBe('/api/v1/realtime/events')
  expect(source.options).toEqual({ withCredentials: true })
  source.emit('ready', { topics: ['tasks'] })
  expect(liveState.status).toBe('connected')
  expect(listener).toHaveBeenCalledWith(['tasks'])
  expect(notifications).toHaveLength(0)
  unsubscribe()
})

it('coalesces invalidations and defers them while a form is dirty', async () => {
  const refresh = vi.fn().mockResolvedValue(undefined)
  let dirty = true
  const scope = effectScope(); scopes.push(scope)
  scope.run(() => useLiveRefresh(['inbound'], refresh, () => dirty))
  publishChanges(['inbound']); publishChanges(['inbound'])
  expect(refresh).not.toHaveBeenCalled()
  expect(liveState.pending).toBe(1)
  dirty = false
  await vi.advanceTimersByTimeAsync(1000)
  expect(refresh).toHaveBeenCalledTimes(1)
  expect(liveState.pending).toBe(0)
})

it('ignores unrelated topics and never refreshes underneath a pending command', async () => {
  const refresh = vi.fn().mockResolvedValue(undefined)
  const scope = effectScope(); scopes.push(scope)
  scope.run(() => useLiveRefresh(['tasks'], refresh))
  publishChanges(['catalog'])
  liveState.writing = 1; publishChanges(['tasks'])
  await vi.advanceTimersByTimeAsync(1000)
  expect(refresh).not.toHaveBeenCalled()
  liveState.writing = 0
  await vi.advanceTimersByTimeAsync(1000)
  expect(refresh).toHaveBeenCalledTimes(1)
})

it('resynchronizes on a fresh handshake after a connection gap', async () => {
  const listener = vi.fn(); const unsubscribe = subscribeChanges(listener)
  startRealtime(vi.fn())
  FakeSource.instances[0].emit('ready', { topics: ['inventory'] })
  FakeSource.instances[0].emit('reconnect')
  expect(FakeSource.instances[0].closed).toBe(true)
  await vi.advanceTimersByTimeAsync(1000)
  FakeSource.instances[1].emit('ready', { topics: ['inventory'] })
  expect(listener).toHaveBeenCalledTimes(2)
  unsubscribe()
})

it('ends revoked sessions once and closes the stream', () => {
  const expired = vi.fn()
  startRealtime(expired)
  FakeSource.instances[0].emit('session-ended')
  FakeSource.instances[0].emit('session-ended')
  expect(expired).toHaveBeenCalledTimes(1)
  expect(FakeSource.instances[0].closed).toBe(true)
})

it('cleans up page listeners and pending counters on navigation', () => {
  const refresh = vi.fn()
  const scope = effectScope()
  scope.run(() => useLiveRefresh(['tasks'], refresh, () => true))
  publishChanges(['tasks'])
  expect(liveState.pending).toBe(1)
  scope.stop()
  expect(liveState.pending).toBe(0)
  publishChanges(['tasks'])
  expect(refresh).not.toHaveBeenCalled()
})

it('queues updates while the tab is hidden and applies them when visible', async () => {
  const refresh = vi.fn().mockResolvedValue(undefined)
  const scope = effectScope(); scopes.push(scope)
  scope.run(() => useLiveRefresh(['tasks'], refresh))
  hidden = true; publishChanges(['tasks'])
  await vi.advanceTimersByTimeAsync(1000)
  expect(refresh).not.toHaveBeenCalled()
  hidden = false
  await vi.advanceTimersByTimeAsync(1000)
  expect(refresh).toHaveBeenCalledTimes(1)
})

it('prefers secure WebSocket with cookie auth and no credentials in URL', () => {
  sockets()
  const listener = vi.fn(); const unsubscribe = subscribeChanges(listener)
  startRealtime(vi.fn())
  const socket = FakeSocket.instances[0]
  expect(socket.url).toBe('wss://warehouse.example/api/v1/realtime/ws')
  expect(FakeSource.instances).toHaveLength(0)
  socket.emit('ready', ['inventory'])
  socket.emit('heartbeat')
  expect(listener).toHaveBeenCalledTimes(1)
  socket.emit('change', ['inventory', 'private-unrecognized-topic'])
  expect(listener).toHaveBeenLastCalledWith(['inventory'])
  unsubscribe()
})

it('falls back to credentialed SSE after repeated WebSocket failures', async () => {
  sockets()
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
  startRealtime(vi.fn())
  FakeSocket.instances[0].onerror?.()
  await vi.advanceTimersByTimeAsync(1000)
  expect(FakeSocket.instances).toHaveLength(2)
  FakeSocket.instances[1].onclose?.()
  await vi.advanceTimersByTimeAsync(2000)
  expect(FakeSource.instances).toHaveLength(1)
  FakeSource.instances[0].emit('ready', { topics: ['tasks'] })
  expect(liveState.status).toBe('connected')
})

it('detects a silent WebSocket and ignores stale messages after cleanup', async () => {
  sockets()
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
  const expired = vi.fn()
  startRealtime(expired)
  const first = FakeSocket.instances[0]
  first.emit('ready', ['tasks'])
  await vi.advanceTimersByTimeAsync(15000)
  expect(first.closed).toBe(true)
  await vi.advanceTimersByTimeAsync(1000)
  const second = FakeSocket.instances[1]
  first.emit('session-ended')
  expect(expired).not.toHaveBeenCalled()
  second.emit('session-ended')
  expect(expired).toHaveBeenCalledTimes(1)
  expect(second.closed).toBe(true)
})
