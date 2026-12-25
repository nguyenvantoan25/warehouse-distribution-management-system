import { describe, expect, it } from 'vitest'
import { centralWarehouseId, warehouseConfigurationError } from '../../src/shared/warehouse'

describe('central warehouse resolution', () => {
  it('uses only the single authorized warehouse', () => {
    expect(centralWarehouseId([{ id: 'warehouse' }])).toBe('warehouse')
    expect(warehouseConfigurationError([{ id: 'warehouse' }])).toBe('')
  })
  it.each([{ warehouses: [] }, { warehouses: [{ id: 'a' }, { id: 'b' }] }])('does not guess an absent or ambiguous warehouse', ({ warehouses }) => {
    expect(centralWarehouseId(warehouses)).toBe('')
    expect(warehouseConfigurationError(warehouses)).not.toBe('')
  })
})
