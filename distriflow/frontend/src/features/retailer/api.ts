import { api } from '../../shared/api/client'
import type { Partner, Warehouse } from '../catalog/api'

export interface RetailerProduct { id: string; code: string; name: string; unit: string; available: number }
export const getRetailerProducts = () => api<RetailerProduct[]>('/inventory/availability')
export async function getRetailerOrganizations() {
  return (await api<Partner[]>('/partners')).filter(p => p.kind === 'RETAILER' && p.active)
}
export async function getRetailerOrderContext() {
  const [owners, warehouses, shippers] = await Promise.all([
    getRetailerOrganizations(), api<Warehouse[]>('/warehouses'), api<{ id: string; name: string }[]>('/shippers'),
  ])
  return { owners, warehouses, shippers }
}
