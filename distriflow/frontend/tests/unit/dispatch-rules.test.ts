import { expect, it } from 'vitest'
import type { Task } from '../../src/shared/types/domain'
import { canAssign, assignmentUnavailable } from '../../src/features/dispatch/dispatch-rules'
const task = { status:'ready_for_handover', shipperAccepted:false, arrivedAtWarehouse:false, shipperId:'' } as Task
it('allows new assignments and changing an assignment before acceptance',()=>{
  expect(canAssign(task)).toBe(true)
  expect(canAssign({...task,shipperId:'assigned'})).toBe(true)
  expect(assignmentUnavailable(task)).toBe('')
})
it('never allows changing a task already accepted or arrived',()=>{
  expect(canAssign({...task,shipperAccepted:true})).toBe(false)
  expect(canAssign({...task,arrivedAtWarehouse:true})).toBe(false)
  expect(assignmentUnavailable({...task,shipperAccepted:true})).toContain('đã nhận')
})
it('never offers assignment for confirmation, delivery or completed states',()=>{
  for(const status of ['pending_confirmations','handed_over','destination_arrived','delivered','completed'] as const) {
    expect(canAssign({...task,status})).toBe(false)
    expect(assignmentUnavailable({...task,status})).toContain('không còn')
  }
})
