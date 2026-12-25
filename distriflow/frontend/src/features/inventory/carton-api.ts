import { api } from '../../shared/api/client'
import { command } from '../../shared/api/commands'
import type { StockDocument } from '../../shared/types/documents'

export type CartonKind = 'inbound' | 'outbound'
export interface CartonPage { total: number; scanned: number; items: { code: string; skuCode: string; skuName: string; state: string; scanned: boolean }[] }
export const getCartons = (kind: CartonKind, id: string, page: number) => api<CartonPage>(`/${kind}-requests/${id}/cartons?offset=${(page - 1) * 100}&limit=100`)
export const getCartonDocument = (kind: CartonKind, id: string) => api<StockDocument>(`/${kind}-requests/${id}/detail`)
export const scanCarton = (kind: CartonKind, id: string, payload: { code: string; condition: string; version: number }) => command<StockDocument>(`/${kind}-requests/${id}/scan-carton`, payload)
