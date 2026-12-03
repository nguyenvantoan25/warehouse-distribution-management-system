import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { auth } from '../../src/app/access'
import { useOutboundDraft, validateOutboundLines } from '../../src/features/retailer/outboundDraft'

const product = { id: 'a', code: 'A', name: 'Sản phẩm A', unit: 'Thùng', available: 10 }
beforeEach(() => { setActivePinia(createPinia()); auth.user = { id: 'dealer-a', username: 'dealer', role: 'RETAILER_OWNER', access: [], csrfToken: '' } })
describe('outbound draft', () => {
  it('adds the exact quantity selected for a product and merges with its existing line', () => {
    const draft = useOutboundDraft()
    draft.add(product, 4); draft.add(product, 3)
    expect(draft.lines).toHaveLength(1)
    expect(draft.totalQuantity).toBe(7)
  })
  it.each([0, -1, 1.5, NaN])('rejects invalid added quantity %s', amount => {
    const draft = useOutboundDraft()
    expect(() => draft.add(product, amount)).toThrow('nguyên dương')
    expect(draft.lines).toHaveLength(0)
  })
  it('merges repeated SKU selections and supports multiple lines', () => {
    const draft = useOutboundDraft()
    draft.add(product); draft.add(product); draft.add({ ...product, id: 'b', code: 'B' })
    expect(draft.lines).toHaveLength(2)
    expect(draft.totalQuantity).toBe(3)
    expect(draft.payloadLines).toEqual([{ sku_id: 'a', quantity: 2 }, { sku_id: 'b', quantity: 1 }])
  })
  it('edits quantities, removes individual lines and clears a draft', () => {
    const draft = useOutboundDraft()
    draft.add(product); draft.setQuantity('a', 5)
    expect(draft.totalQuantity).toBe(5)
    draft.remove('a'); expect(draft.lines).toHaveLength(0)
    draft.add(product); draft.clear(); expect(draft.lines).toHaveLength(0)
  })
  it.each([0, -1, 1.5, NaN, 11])('blocks invalid draft quantity %s', quantity => {
    const draft = useOutboundDraft(); draft.add(product); draft.setQuantity('a', quantity)
    expect(draft.issue).not.toBe('')
  })
  it('rechecks the latest availability without silently changing requested quantities', () => {
    const draft = useOutboundDraft(); draft.add(product); draft.setQuantity('a', 5)
    draft.refresh([{ ...product, available: 2 }])
    expect(draft.lines[0]?.quantity).toBe(5)
    expect(draft.issue).toContain('chỉ còn 2')
    expect(() => validateOutboundLines(draft.payloadLines, [])).toThrow('không còn')
  })
  it('prevents adding more than the recorded availability', () => {
    const draft = useOutboundDraft(); draft.add({ ...product, available: 1 })
    expect(() => draft.add({ ...product, available: 1 })).toThrow('chỉ còn 1')
    expect(draft.totalQuantity).toBe(1)
  })
  it('locks a pending unknown result and keeps exactly the original request', () => {
    const draft = useOutboundDraft(); draft.add(product)
    draft.pendingRequest = { owner_id: 'owner', warehouse_id: 'wh', shipper_mode: 'DISTRIFLOW', shipper_id: '', lines: draft.payloadLines }
    draft.setQuantity('a', 5); draft.remove('a'); draft.clear()
    expect(() => draft.add(product)).toThrow('chờ xác minh')
    expect(draft.totalQuantity).toBe(1)
    draft.complete(); expect(draft.lines).toHaveLength(0); expect(draft.pendingRequest).toBeNull()
  })
  it('clears all draft and pending state on account change or logout', () => {
    const draft = useOutboundDraft(); draft.add(product)
    draft.recipientId = 'owner'; draft.warehouseId = 'wh'; draft.shipperMode = 'OWNER_ASSIGNED'; draft.shipperId = 'person'
    auth.user = { ...auth.user!, id: 'another-dealer' }
    expect(draft.lines).toHaveLength(0)
    expect(draft.recipientId).toBe(''); expect(draft.warehouseId).toBe('')
    expect(draft.shipperMode).toBe('DISTRIFLOW'); expect(draft.shipperId).toBe('')
    draft.add(product); auth.user = null
    expect(draft.lines).toHaveLength(0)
  })
  it('rejects duplicate SKU payload lines', () => {
    expect(() => validateOutboundLines([{ sku_id: 'a', quantity: 1 }, { sku_id: 'a', quantity: 1 }], [product])).toThrow('một dòng')
  })
})
