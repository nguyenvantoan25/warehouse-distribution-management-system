<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import { FileOutput, Plus, Minus, Trash2, RefreshCw, PackageCheck } from 'lucide-vue-next'
import { auth } from '../../app/access'
import { ApiError } from '../../shared/api/client'
import { command } from '../../shared/api/commands'
import { centralWarehouseId, warehouseConfigurationError } from '../../shared/warehouse'
import type { StockDocument } from '../../shared/types/documents'
import { getRetailerProducts, getRetailerOrderContext } from './api'
import { useOutboundDraft, validateOutboundLines } from './outboundDraft'

const draft = useOutboundDraft()
const router = useRouter()
const loading = ref(true)
const loadError = ref('')
const notice = useNotice()
const context = ref<Awaited<ReturnType<typeof getRetailerOrderContext>>>({ owners: [], warehouses: [], shippers: [] })
const { recipientId: owner, warehouseId: warehouse, shipperMode: mode, shipperId: shipper } = storeToRefs(draft)
async function load(silent: unknown = false) {
  silent = silent === true;
  if (!silent) loading.value = true; loadError.value = ''
  if (!draft.pendingRequest) notice.value = ''
  try {
    const [products, result] = await Promise.all([getRetailerProducts(), getRetailerOrderContext()])
    draft.refresh(products); context.value = result
    if (!silent && !result.owners.some(p => p.id === owner.value)) owner.value = result.owners[0]?.id ?? ''
    warehouse.value = centralWarehouseId(result.warehouses)
    loadError.value = warehouseConfigurationError(result.warehouses)
  } catch (e) { loadError.value = e instanceof Error ? e.message : 'Không tải được dữ liệu để gửi phiếu.' }
  finally { loading.value = false }
}
async function send() {
  if (draft.submitting || !draft.lines.length || (!draft.pendingRequest && (loading.value || loadError.value))) return
  if (!draft.pendingRequest && (!owner.value || !warehouse.value || (mode.value === 'OWNER_ASSIGNED' && !shipper.value))) {
    notice.value = 'Chọn đại lý và phương án nhận hàng đầy đủ; kho tổng phải khả dụng.'; return
  }
  const actor = auth.user?.id
  draft.submitting = true; notice.value = ''
  try {
    if (!draft.pendingRequest) {
      const latest = await getRetailerProducts()
      if (auth.user?.id !== actor) throw new Error('Tài khoản đã thay đổi. Vui lòng đăng nhập lại.')
      draft.refresh(latest)
      const lines = draft.payloadLines.map(line => ({ ...line }))
      validateOutboundLines(lines, latest)
      draft.pendingRequest = { owner_id: owner.value, warehouse_id: warehouse.value, shipper_mode: mode.value, shipper_id: mode.value === 'OWNER_ASSIGNED' ? shipper.value : '', lines }
    }
    const result = await command<StockDocument>('/outbound-requests', draft.pendingRequest)
    if (auth.user?.id === actor) {
      draft.complete()
      await router.push({ path: '/retailer/outbounds', query: { request: result.id } })
    }
  } catch (e) {
    if (e instanceof ApiError && e.status < 500) draft.pendingRequest = null
    notice.value = draft.pendingRequest
      ? 'Chưa xác định kết quả gửi. Phiếu được giữ nguyên và khóa chỉnh sửa; bấm Gửi lại cùng yêu cầu để kiểm tra, không tạo phiếu trùng.'
      : e instanceof Error ? e.message : 'Chưa gửi được phiếu. Phiếu xuất được giữ nguyên.'
  } finally { draft.submitting = false }
}
onMounted(load)
import { useNotice } from '../../shared/feedback/notifications'
useLiveRefresh(['inventory', 'catalog', 'shippers'], () => load(true), () => loading.value || draft.submitting || !!draft.pendingRequest)
</script>

<template>
  <div class="ops-page-heading"><div><h2>Phiếu xuất đang soạn</h2></div><RouterLink to="/retailer/inventory" class="ops-button secondary">Tiếp tục chọn hàng</RouterLink></div>
  <p v-if="loadError" class="ops-alert error" role="alert">{{ loadError }} <button class="ops-button secondary" @click="load">Thử tải lại</button></p>
  <p v-if="notice" class="ops-alert error" role="alert">{{ notice }}</p>
  <p v-if="draft.pendingRequest && !draft.submitting && !notice" class="ops-alert" role="status">Yêu cầu trước chưa rõ kết quả. Phiếu đang khóa chỉnh sửa; gửi lại cùng yêu cầu để kiểm tra mà không tạo phiếu trùng.</p>
  <p v-if="draft.issue && !draft.pendingRequest" class="ops-alert error" role="alert">{{ draft.issue }}</p>
  <section v-if="!draft.lines.length" class="retailer-export-empty"><FileOutput :size="42"/><h2>Phiếu đang soạn chưa có hàng</h2><RouterLink class="ops-button" to="/retailer/inventory">Chọn sản phẩm</RouterLink></section>
  <div v-else class="retailer-export-grid">
    <section class="ops-panel retailer-export-items" aria-label="Hàng trong phiếu">
      <div class="ops-panel-heading"><h2>{{ draft.lines.length }} mặt hàng đã chọn</h2><button class="ops-button secondary" :disabled="draft.locked" @click="draft.clear">Xóa toàn bộ dòng hàng</button></div>
      <article v-for="line in draft.lines" :key="line.id" class="retailer-export-line" :aria-label="line.code">
        <div class="retailer-export-product"><span>{{ line.code }}</span><h2>{{ line.name }}</h2><p>Còn {{ line.available.toLocaleString('vi-VN') }} {{ line.unit }} khả dụng</p></div>
        <div class="retailer-export-controls"><label :for="`export-qty-${line.id}`">Số lượng ({{ line.unit }})</label><div class="retailer-export-quantity"><button :disabled="draft.locked || line.quantity <= 1" :aria-label="`Giảm ${line.code}`" @click="draft.setQuantity(line.id, line.quantity - 1)"><Minus :size="15"/></button><input :id="`export-qty-${line.id}`" :value="line.quantity" :aria-label="`Số lượng ${line.code}`" :disabled="draft.locked" type="number" min="1" :max="line.available" step="1" required @input="draft.setQuantity(line.id, Number(($event.target as HTMLInputElement).value))"/><button :disabled="draft.locked || line.quantity >= line.available" :aria-label="`Tăng ${line.code}`" @click="draft.setQuantity(line.id, line.quantity + 1)"><Plus :size="15"/></button></div></div>
        <button class="retailer-icon" :aria-label="`Xóa ${line.code} khỏi phiếu`" :disabled="draft.locked" @click="draft.remove(line.id)"><Trash2 :size="18"/></button>
      </article>
    </section>
    <form class="ops-panel retailer-export-summary" @submit.prevent="send">
      <h2>Tóm tắt phiếu xuất</h2><p class="retailer-export-total"><span>Mặt hàng</span><b>{{ draft.lines.length }} SKU</b></p><p class="retailer-export-total"><span>Tổng số lượng</span><b>{{ draft.totalQuantity.toLocaleString('vi-VN') }} Thùng</b></p>
      <p v-if="loading" class="module-note">Đang tải cấu hình nhận hàng…</p>
      <fieldset :disabled="loading || draft.locked"><label>Đại lý nhận hàng<select v-model="owner" required aria-label="Đại lý nhận hàng"><option value="">Chọn đại lý</option><option v-for="p in context.owners" :key="p.id" :value="p.id">{{ p.name }}</option></select></label><label>Phương án nhận hàng<select v-model="mode" aria-label="Phương án nhận hàng"><option value="DISTRIFLOW">DistriFlow điều phối</option><option value="OWNER_ASSIGNED">Đại lý chỉ định shipper</option></select></label><label v-if="mode === 'OWNER_ASSIGNED'">Shipper chỉ định<select v-model="shipper" required aria-label="Shipper chỉ định"><option value="">Chọn shipper</option><option v-for="s in context.shippers" :key="s.id" :value="s.id">{{ s.name }}</option></select></label></fieldset>
      <p class="module-note">Gửi phiếu chưa giữ hàng. Kho giữ hàng khi duyệt.</p>
      <button class="ops-button retailer-export-submit" :disabled="draft.submitting || (!draft.pendingRequest && (loading || !!loadError || !!draft.issue || !owner || !warehouse))"><PackageCheck :size="18"/> {{ draft.submitting ? 'Đang gửi…' : draft.pendingRequest ? 'Gửi lại cùng yêu cầu' : 'Gửi phiếu xuất lên kho' }}</button>
      <button type="button" class="ops-button secondary retailer-export-refresh" :disabled="draft.locked || loading" @click="load"><RefreshCw :size="15"/> Cập nhật khả dụng</button>
    </form>
  </div>
  <p class="retailer-export-draft-note">Phiếu chưa lưu: tải lại trang hoặc đăng xuất sẽ mất nội dung đang soạn.</p>
</template>

<style scoped>
.retailer-export-grid{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(320px,1fr);gap:24px;align-items:start}.retailer-export-line{display:flex;align-items:center;gap:20px;padding:24px;border-top:1px solid #e2e8f0}.retailer-export-product{flex:1;min-width:0}.retailer-export-product>span{font-size:13px;color:#94a3b8;overflow-wrap:anywhere}.retailer-export-product h2{font-size:16px;margin:6px 0;line-height:1.6}.retailer-export-product p{font-size:13px;color:#64748b;margin:0}.retailer-export-controls label{font-size:13px;margin:0 0 8px;color:#64748b}.retailer-export-quantity{display:flex;border:1px solid #dce4ef;border-radius:9px;overflow:hidden}.retailer-export-quantity button{display:grid;place-items:center;width:36px;min-height:40px;background:#f8fafc;color:#475569;padding:0;border-radius:0}.retailer-export-quantity input{width:76px;height:40px;margin:0;border:0;border-radius:0;text-align:center;font:inherit;font-size:14px;padding:0 4px}.retailer-export-summary{padding:24px}.retailer-export-summary h2{margin:0 0 24px}.retailer-export-total{display:flex;justify-content:space-between;gap:12px;font-size:14px;color:#64748b}.retailer-export-total b{color:#047857}.retailer-export-summary fieldset{margin:20px 0;padding:0;border:0;min-width:0}.retailer-export-summary label{font-size:14px;color:#475569;margin:16px 0 0}.retailer-export-summary select{display:block;width:100%;height:42px;margin-top:8px;padding:0 12px;background:white;border:1px solid #dce4ef;border-radius:9px;font:inherit;font-size:14px}.retailer-export-summary .module-note{font-size:13px;line-height:1.8;margin-bottom:20px}.retailer-export-submit,.retailer-export-refresh{width:100%;justify-content:center;min-height:44px}.retailer-export-refresh{margin-top:12px}.retailer-export-empty{display:flex;align-items:center;justify-content:center;flex-direction:column;min-height:330px;text-align:center;background:white;border:1px solid #e2e8f0;border-radius:14px;padding:28px;color:#64748b}.retailer-export-empty h2{color:#0f172a}.retailer-export-empty p{font-size:14px;line-height:1.8}.retailer-export-draft-note{font-size:13px;color:#64748b;line-height:1.8;margin-top:24px}
@media(max-width:1000px){.retailer-export-grid{grid-template-columns:1fr}.retailer-export-line{gap:16px}.retailer-export-summary{max-width:none}}@media(max-width:520px){.retailer-export-line{padding:20px 16px;flex-wrap:wrap;gap:12px}.retailer-export-product{flex-basis:calc(100% - 60px)}.retailer-export-controls{order:2}.retailer-export-line>.retailer-icon{margin-left:auto}.retailer-export-items .ops-panel-heading{align-items:flex-start;flex-wrap:wrap;gap:12px}}
.retailer-export-summary select{appearance:none;padding-right:36px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 12px center;background-size:16px}
</style>
