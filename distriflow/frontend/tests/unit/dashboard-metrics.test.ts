import { expect, it } from 'vitest'
import type { Task, HandoverStatus } from '../../src/shared/types/domain'
import { countStatuses, warehouseAction, warehouseQueue, statusGroups } from '../../src/features/dashboard/dashboard-metrics'

function task(id: string, status: HandoverStatus, shipperId = 'shipper', shipperAccepted = true): Task {
  return { id, code: id, status, shipperId, shipperAccepted, warehouseName: 'Kho kiểm thử', packages: ['A'], scannedCodes: [], arrivedAtWarehouse: false, version: 1, shipperName: 'Người nhận kiểm thử' }
}
it('counts mutually exclusive delivery stages without treating issue or delivery as completion', () => {
  const tasks = statusGroups.map(group => task(group.status, group.status))
  const groups = countStatuses(tasks)
  expect(groups.every(group => group.count === 1)).toBe(true)
  expect(groups.reduce((sum, group) => sum + group.count, 0)).toBe(tasks.length)
  expect(groups.find(group => group.status === 'completed')?.count).toBe(1)
})
it('puts confirmations before assignment and waiting, never putting delivered work in the warehouse queue', () => {
  const tasks = [task('BG10','ready_for_handover'), task('BG2','ready_for_handover'),
    task('unassigned','ready_for_handover','',false), task('waiting','ready_for_handover','shipper',false),
    task('confirm','pending_confirmations'), task('delivered','delivered'), task('complete','completed')]
  expect(warehouseQueue(tasks).map(item => item.task.id)).toEqual(['confirm','unassigned','waiting','BG2','BG10'])
  expect(warehouseAction(task('transit','handed_over'))).toBeNull()
})
it('does not confuse missing shipper assignment with waiting for an assigned shipper', () => {
  expect(warehouseAction(task('unassigned','ready_for_handover','',false))?.label).toBe('Chưa phân công shipper')
  expect(warehouseAction(task('waiting','ready_for_handover','shipper',false))?.label).toBe('Chờ shipper nhận nhiệm vụ')
})
it('empty snapshots have no actions or invented percentages', () => {
  expect(warehouseQueue([])).toEqual([])
  expect(countStatuses([]).every(group => group.count === 0)).toBe(true)
})
