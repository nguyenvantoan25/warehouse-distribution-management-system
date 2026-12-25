import { afterEach, expect, it, vi } from 'vitest'
import { api } from '../../src/shared/api/client'
import { command } from '../../src/shared/api/commands'
import { clearNotices, notifications } from '../../src/shared/feedback/notifications'

afterEach(() => { clearNotices(); vi.unstubAllGlobals() })

it('does not notify for the normal unauthenticated session probe', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status: 401 })))
  await expect(api('/auth/me')).rejects.toThrow()
  expect(notifications).toHaveLength(0)
})

it('notifies the actual server error without adding success feedback', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: { message: 'Không đủ tồn kho.' } }), { status: 409 })))
  await expect(command('/unit-test-reject', {})).rejects.toThrow('Không đủ tồn kho.')
  expect(notifications).toHaveLength(1)
  expect(notifications[0].tone).toBe('error')
})

it('retains the idempotency key on an unknown network result', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('Network failed')).mockResolvedValueOnce(new Response('{"ok":true}'))
  vi.stubGlobal('fetch', fetcher)
  await expect(command('/unit-test-retry', { quantity: 1 })).rejects.toThrow()
  expect(notifications[0].message).toContain('Chưa xác định')
  expect(notifications.some(n => n.tone === 'success')).toBe(false)
  await command('/unit-test-retry', { quantity: 1 })
  const first = fetcher.mock.calls[0][1] as RequestInit
  const retry = fetcher.mock.calls[1][1] as RequestInit
  expect(first.body).toBe(retry.body)
  expect((first.headers as Record<string, string>)['Idempotency-Key']).toBe((retry.headers as Record<string, string>)['Idempotency-Key'])
  expect(notifications[0].tone).toBe('success')
})

it('does not treat malformed success responses as a confirmed write', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>proxy</html>')))
  await expect(command('/unit-test-invalid-json', {})).rejects.toThrow('Chưa xác định')
  expect(notifications.every(n => n.tone !== 'success')).toBe(true)
})

it('accepts an empty 204 command response', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })))
  await expect(command('/unit-test-no-content', {})).resolves.toBeUndefined()
  expect(notifications[0].tone).toBe('success')
})
