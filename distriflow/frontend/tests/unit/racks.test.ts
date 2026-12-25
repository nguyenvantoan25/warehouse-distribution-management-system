import { describe, expect, it } from 'vitest'
import { coordinateKey, levelPolicy, locationLoad, matchesRack, suggestedCode } from '../../src/features/inventory/rack-map'
import type { RackLocation } from '../../src/features/inventory/rack-api'

describe('single rack map', () => {
  it('keeps the existing storage grades and capacities on all five levels', () => {
    for (let level = 1; level <= 5; level++) {
      expect(levelPolicy(level)).toEqual({ grade: 6 - level, capacity: 1 })
    }
  })
  it('uses recorded stock, not available stock, for capacity and never sums incompatible units', () => {
    const location: RackLocation = { id: 'x', code: 'x', row: 1, level: 1, column: 1, status: 'reserved', items: [
      { id: 'a', skuCode: 'a', skuName: 'A', ownerName: 'Kho', unit: 'Thùng', onHand: 300, available: 100, reserved: 200, unavailable: 0 },
      { id: 'b', skuCode: 'b', skuName: 'B', ownerName: 'Kho', unit: 'Thùng', onHand: 250, available: 250, reserved: 0, unavailable: 0 },
    ] }
    expect(locationLoad(location, 1)).toEqual({ quantity: 550, capacity: 1, percent: 55000 })
    expect(locationLoad({ ...location, items: [] }, 1)).toEqual({ quantity: 0, capacity: 1, percent: 0 })
    expect(locationLoad(undefined, 1).quantity).toBeNull()
    location.items[0]!.unit = 'hộp'
    expect(locationLoad(location, 1).percent).toBeNull()
    expect(location.items[0]!.onHand).toBe(300)
  })
  it('represents 10000 independent positions across 20 racks, 5 levels and 100 columns', () => {
    const keys = new Set<string>(); const codes = new Set<string>()
    for (let row = 1; row <= 20; row++) for (let level = 1; level <= 5; level++) {
      for (let column = 1; column <= 100; column++) {
        keys.add(coordinateKey(row, level, column))
        codes.add(suggestedCode(row, level, column))
      }
    }
    expect(keys.size).toBe(10000); expect(codes.size).toBe(10000)
    expect(suggestedCode(20, 5, 100)).toBe('K20-T05-C100')
  })
  it('does not treat an unconfigured cell as an empty registered location', () => {
    expect(matchesRack(undefined, '', 'unconfigured')).toBe(true)
    expect(matchesRack(undefined, '', 'empty')).toBe(false)
    expect(matchesRack(undefined, 'SKU', '')).toBe(false)
  })
  it('matches real location, SKU and owner data together with status', () => {
    const location: RackLocation = { id: 'a', code: 'H01-T01-C01', row: 1, level: 1, column: 1,
      status: 'reserved', items: [{ id: 'i', skuCode: 'SKU-1', skuName: 'Hàng kiểm thử',
        ownerName: 'Chủ hàng A', unit: 'hộp', onHand: 10, reserved: 2, unavailable: 0, available: 8 }] }
    expect(matchesRack(location, 'sku-1', 'reserved')).toBe(true)
    expect(matchesRack(location, 'Chủ hàng A', '')).toBe(true)
    expect(matchesRack(location, 'sku-1', 'empty')).toBe(false)
    expect(matchesRack(location, 'không có', '')).toBe(false)
  })
})
