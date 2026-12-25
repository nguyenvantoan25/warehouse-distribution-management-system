import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'
import { usePagination } from '../../src/shared/composables/usePagination'
import { clearNotices, dismissNotice, notifications, notify, useNotice } from '../../src/shared/feedback/notifications'
import { confirmation, confirmAction, finishConfirmation } from '../../src/shared/feedback/confirm'

afterEach(() => { clearNotices(); finishConfirmation(false); vi.useRealTimers() })

describe('permission-scoped pagination', () => {
  it('slices first, middle and last pages without losing records', () => {
    const scope = effectScope()
    scope.run(() => {
      const rows = ref(Array.from({ length: 25 }, (_, i) => i + 1))
      const p = usePagination(rows)
      expect(p.items.value).toEqual(rows.value.slice(0, 10))
      p.page.value = 2
      expect(p.items.value).toEqual(rows.value.slice(10, 20))
      p.page.value = 3
      expect(p.items.value).toEqual([21, 22, 23, 24, 25])
      expect(p.total.value).toBe(25)
    })
    scope.stop()
  })
  it('clamps after deletion, handles empty data and resets page size', () => {
    const scope = effectScope()
    scope.run(() => {
      const rows = ref(Array.from({ length: 21 }, (_, i) => i))
      const p = usePagination(rows)
      p.page.value = 3
      rows.value.pop()
      expect(p.page.value).toBe(2)
      p.pageSize.value = 20
      expect(p.page.value).toBe(1)
      rows.value = []
      expect(p.items.value).toEqual([])
      expect(p.currentPage.value).toBe(1)
      expect(p.pageCount.value).toBe(1)
    })
    scope.stop()
  })
  it('returns to page one when a filter changes', () => {
    const scope = effectScope()
    scope.run(() => {
      const query = ref('')
      const p = usePagination(Array.from({ length: 30 }, (_, i) => i), query)
      p.page.value = 3
      query.value = 'SKU'
      expect(p.page.value).toBe(1)
    })
    scope.stop()
  })
})

describe('notification lifecycle', () => {
  it('shows realtime popups without double-counting the persistent inbox event', () => {
    notify('Phiếu nhập có thay đổi từ máy chủ.', 'info', { read: true })
    expect(notifications[0].visible).toBe(true)
    expect(notifications.filter(n => !n.read)).toHaveLength(0)
    notify('Đã lưu thay đổi.', 'success')
    expect(notifications.filter(n => !n.read)).toHaveLength(1)
  })
  it('deduplicates and replaces generic command feedback', () => {
    vi.useFakeTimers()
    notify('Đã ghi nhận thao tác.', 'success')
    notify('Đã lưu sản phẩm.', 'success')
    notify('Đã lưu sản phẩm.', 'success')
    expect(notifications).toHaveLength(1)
    expect(notifications[0].message).toBe('Đã lưu sản phẩm.')
  })
  it('bounds visible popups and session history and clears all timers', () => {
    vi.useFakeTimers()
    for (let i = 0; i < 40; i++) notify(`Thông báo ${i}`)
    expect(notifications).toHaveLength(30)
    expect(notifications.filter(n => n.visible)).toHaveLength(4)
    clearNotices()
    expect(vi.getTimerCount()).toBe(0)
    expect(notifications).toHaveLength(0)
  })
  it('dismisses popups but retains history', () => {
    vi.useFakeTimers()
    const id = notify('Mất kết nối', 'error')!
    vi.advanceTimersByTime(6000)
    expect(notifications[0].visible).toBe(true)
    dismissNotice(id)
    expect(notifications[0].visible).toBe(false)
    expect(notifications).toHaveLength(1)
  })
  it('does not describe an unknown result as success', async () => {
    const scope = effectScope()
    const notice = scope.run(() => useNotice())!
    notice.value = 'Chưa xác định kết quả gửi.'
    await nextTick()
    expect(notifications[0].tone).toBe('warning')
    scope.stop()
  })
})

describe('confirmation', () => {
  it('resolves cancellation without confirming the action', async () => {
    const pending = confirmAction('Xóa tài khoản?')
    expect(confirmation.value?.message).toBe('Xóa tài khoản?')
    finishConfirmation(false)
    expect(await pending).toBe(false)
    expect(confirmation.value).toBeNull()
  })
  it('confirms explicitly and rejects a concurrent dialog', async () => {
    const pending = confirmAction('Xác nhận nhập?')
    expect(await confirmAction('Thao tác khác')).toBe(false)
    finishConfirmation(true)
    expect(await pending).toBe(true)
  })
})
