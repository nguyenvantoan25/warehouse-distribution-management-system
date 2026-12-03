import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { auth } from '../../app/access'
import type { RetailerProduct } from './api'

export interface OutboundDraftLine extends RetailerProduct { quantity: number }
export interface OutboundDraftPayload {
  owner_id: string
  warehouse_id: string
  shipper_mode: 'DISTRIFLOW' | 'OWNER_ASSIGNED'
  shipper_id: string
  lines: { sku_id: string; quantity: number }[]
}
export function validateOutboundLines(lines: OutboundDraftPayload['lines'], products: RetailerProduct[]) {
  if (!lines.length || lines.length > 100) throw new Error('Một phiếu cần từ 1 đến 100 mặt hàng.')
  if (new Set(lines.map(line => line.sku_id)).size !== lines.length) throw new Error('Mỗi SKU chỉ được có một dòng trong phiếu.')
  for (const line of lines) {
    const product = products.find(p => p.id === line.sku_id)
    if (!product) throw new Error('Một mặt hàng không còn trong danh mục được cấp. Hãy cập nhật phiếu đang soạn.')
    if (!Number.isInteger(line.quantity) || line.quantity < 1 || line.quantity > 10000000) throw new Error(`${product.code}: số Thùng phải là số nguyên dương.`)
    if (line.quantity > product.available) throw new Error(`${product.code}: chỉ còn ${product.available.toLocaleString('vi-VN')} ${product.unit} khả dụng. Hãy giảm số lượng.`)
  }
}

// A client-side draft only. It never changes stock or creates a document by itself.
export const useOutboundDraft = defineStore('retailer-outbound-draft', () => {
  const lines = ref<OutboundDraftLine[]>([])
  const submitting = ref(false)
  const pendingRequest = ref<OutboundDraftPayload | null>(null)
  const recipientId = ref('')
  const warehouseId = ref('')
  const shipperMode = ref<'DISTRIFLOW' | 'OWNER_ASSIGNED'>('DISTRIFLOW')
  const shipperId = ref('')
  const locked = computed(() => submitting.value || pendingRequest.value !== null)
  const totalQuantity = computed(() => lines.value.reduce((sum, line) => sum + (Number.isInteger(line.quantity) && line.quantity > 0 ? line.quantity : 0), 0))
  const payloadLines = computed(() => lines.value.map(line => ({ sku_id: line.id, quantity: line.quantity })))
  const issue = computed(() => {
    if (!lines.value.length) return ''
    try { validateOutboundLines(payloadLines.value, lines.value); return '' }
    catch (e) { return e instanceof Error ? e.message : 'Phiếu xuất chưa hợp lệ.' }
  })
  function add(product: RetailerProduct, amount = 1) {
    if (locked.value) throw new Error('Phiếu đang gửi hoặc chờ xác minh yêu cầu trước. Hãy xử lý xong trước khi thêm hàng.')
    const existing = lines.value.find(line => line.id === product.id)
    if (!Number.isInteger(amount) || amount < 1) throw new Error('Số Thùng thêm vào phiếu phải là số nguyên dương.')
    const quantity = (existing?.quantity ?? 0) + amount
    validateOutboundLines([{ sku_id: product.id, quantity }], [product])
    if (!existing && lines.value.length >= 100) throw new Error('Một phiếu tối đa 100 mặt hàng.')
    if (existing) Object.assign(existing, product, { quantity })
    else lines.value.push({ ...product, quantity })
  }
  function setQuantity(id: string, quantity: number) {
    if (locked.value) return
    const line = lines.value.find(item => item.id === id)
    if (line) line.quantity = quantity
  }
  function remove(id: string) { if (!locked.value) lines.value = lines.value.filter(line => line.id !== id) }
  function clear() { if (!locked.value) lines.value = [] }
  function refresh(products: RetailerProduct[]) {
    for (const line of lines.value) {
      const product = products.find(p => p.id === line.id)
      if (product) Object.assign(line, product)
      else line.available = 0
    }
  }
  function complete() {
    lines.value = []; pendingRequest.value = null
    recipientId.value = ''; warehouseId.value = ''; shipperMode.value = 'DISTRIFLOW'; shipperId.value = ''
  }
  watch(() => auth.user?.id, () => { complete(); submitting.value = false }, { flush: 'sync' })
  return { lines, submitting, pendingRequest, recipientId, warehouseId, shipperMode, shipperId, locked, totalQuantity, payloadLines, issue, add, setQuantity, remove, clear, refresh, complete }
})
