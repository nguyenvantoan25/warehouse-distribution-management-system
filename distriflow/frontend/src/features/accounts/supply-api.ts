import { api } from '../../shared/api/client'
import type { Partner, Sku, Supply } from '../catalog/api'

/** Admin API responses stay permission-scoped; never paginate other suppliers' rows. */
export async function getSupplierCatalog(supplierId: string) {
  const [partners, skus, supplies] = await Promise.all([
    api<Partner[]>('/partners'), api<Sku[]>('/skus'), api<Supply[]>('/supply-relationships'),
  ])
  return {
    supplier: partners.find(p => p.id === supplierId && p.kind === 'SUPPLIER'),
    skus,
    supplies: supplies.filter(s => s.supplier_id === supplierId),
  }
}
