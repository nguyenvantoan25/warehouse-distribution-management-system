import { api } from '../../shared/api/client'
export interface AccountSummary { id: string; username: string; role: string; organizationIds: string[]; active: boolean }
export const getAccounts = () => api<AccountSummary[]>('/accounts')
