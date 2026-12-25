import { api } from '../../shared/api/client'
import type { Task } from '../../shared/types/domain'

export interface DashboardData {
  dataSource: { storage: string; generatedAt: string; scope: string | null }
  flow: { date: string; quantity: number }[]
  readyHandover: number
  tasks: Task[]
}
export const getDashboard = () => api<DashboardData>('/dashboard')
