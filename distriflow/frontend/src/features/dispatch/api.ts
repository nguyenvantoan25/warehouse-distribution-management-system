import { api } from '../../shared/api/client'
import { command } from '../../shared/api/commands'
import type { Task } from '../../shared/types/domain'
export interface Shipper { id: string; name: string }
export const getDispatchTasks = () => api<Task[]>('/pickup-tasks')
export const getDispatchShippers = () => api<Shipper[]>('/shippers')
export const getDispatchTask = (id: string) => api<Task>(`/pickup-tasks/${encodeURIComponent(id)}`)
export const assignTask = (task: Task, shipperId: string) => command<Task>(`/pickup-tasks/${encodeURIComponent(task.id)}/assign`, { version: task.version, shipper_id: shipperId })
