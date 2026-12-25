import { api } from '../../shared/api/client'
import { command } from '../../shared/api/commands'
import type { StockDocument } from '../../shared/types/documents'
export const getInbounds = () => api<StockDocument[]>('/inbound-requests')
export const inboundCommand = (id: string, action: 'review' | 'receive' | 'putaway', payload: unknown) => command<StockDocument>(`/inbound-requests/${id}/${action}`, payload)
export interface SupplierProduct { id: string; code: string; name: string; unit: string }
export const getSupplierIntake = () => api<{ products: SupplierProduct[] }>('/inbound-requests/supplier-context')
export const submitSupplierIntake = (lines: { sku_id: string; quantity: number }[]) => command<StockDocument>('/inbound-requests/from-supplier', { lines })
