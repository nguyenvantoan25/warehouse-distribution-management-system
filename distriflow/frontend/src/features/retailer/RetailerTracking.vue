<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { useNotice } from '../../shared/feedback/notifications'

import { computed, onMounted, ref } from 'vue'
import { RefreshCw, Truck, Check } from 'lucide-vue-next'
import { getOutbounds } from '../outbound/api'
import type { StockDocument } from '../../shared/types/documents'
import StatusBadge from '../../shared/components/StatusBadge.vue'

const documents = ref<StockDocument[]>([])
const loading = ref(true)
const error = useNotice('error')
const selectedId = ref('')
const selected = computed(() => documents.value.find(d => d.id === selectedId.value))
const steps = [
  { status: 'submitted', label: 'Đã tiếp nhận' },
  { status: 'approved', label: 'Kho đã duyệt' },
  { status: 'picked', label: 'Đã soạn hàng' },
  { status: 'packed', label: 'Đã đóng kiện' },
  { status: 'handed_over', label: 'Đã xuất kho · Đang giao' },
  { status: 'destination_arrived', label: 'Shipper đã đến đại lý' },
  { status: 'delivered', label: 'Shipper đã giao · Chờ xác nhận nhận hàng' },
  { status: 'completed', label: 'Đại lý đã nhận · Hoàn thành' },
]
const currentStep = computed(() => steps.findIndex(s => s.status === selected.value?.status))
async function load(silent: unknown = false) {
  silent = silent === true;
  if (!silent) loading.value = true; error.value = ''
  try {
    documents.value = await getOutbounds()
    if (!documents.value.some(d => d.id === selectedId.value)) selectedId.value = documents.value.find(d => d.status !== 'cancelled')?.id ?? documents.value[0]?.id ?? ''
  } catch (e) { error.value = e instanceof Error ? e.message : 'Không tải được tiến độ phiếu xuất' }
  finally { loading.value = false }
}
onMounted(load)
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
const { items: trackedRows, page: trackedPage, pageSize: trackedSize } = usePagination(documents)
useLiveRefresh(['outbound'], () => load(true), () => loading.value)
</script>
<template>
  <div class="ops-page-heading"><div><h1>Theo dõi giao nhận</h1></div><button class="ops-button secondary" :disabled="loading" @click="load"><RefreshCw :size="16"/> Làm mới</button></div>
  <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p>
  <p v-if="loading" class="ops-loading">Đang tải tiến độ…</p>
  <section v-else-if="!error && !documents.length" class="retailer-tracking-empty"><Truck :size="42"/><h2>Chưa có phiếu xuất để theo dõi</h2><RouterLink to="/retailer/inventory" class="ops-button">Xem danh mục</RouterLink></section>
  <div v-else-if="!error" class="retailer-tracking-grid">
    <section class="ops-panel retailer-order-picker"><h2>Phiếu xuất của bạn</h2><button v-for="doc in trackedRows" :key="doc.id" :class="{ selected: doc.id === selectedId }" :aria-pressed="doc.id === selectedId" @click="selectedId = doc.id"><span><b>{{ doc.code }}</b><small>{{ doc.warehouseName }}</small></span><StatusBadge :status="doc.status"/></button><PaginationBar v-model:page="trackedPage" v-model:page-size="trackedSize" :total="documents.length" label="phiếu theo dõi" :disabled="loading"/></section>
    <section v-if="selected" class="ops-panel retailer-progress"><div class="retailer-progress-heading"><div><p>{{ selected.code }}</p><h2>Tiến độ nhận hàng</h2></div><StatusBadge :status="selected.status"/></div><p v-if="selected.status === 'cancelled'" class="ops-alert">Yêu cầu đã hủy. Không tiếp tục xử lý hoặc giao nhận.</p><ol v-else class="retailer-progress-list"><li v-for="(step,index) in steps" :key="step.status" :class="{ complete: index < currentStep, current: index === currentStep }" :aria-current="index === currentStep ? 'step' : undefined"><span><Check v-if="index < currentStep" :size="15"/><template v-else>{{ index + 1 }}</template></span><div><b>{{ step.label }}</b><small v-if="index === currentStep">Trạng thái hiện tại từ kho</small></div></li></ol><div class="retailer-progress-summary"><p><span>Kho xử lý</span><b>{{ selected.warehouseName }}</b></p><p><span>Đại lý nhận</span><b>{{ selected.ownerName }}</b></p><p><span>Mặt hàng</span><b>{{ selected.lines.length }} SKU</b></p></div><RouterLink :to="{ path: '/retailer/outbounds', query: { request: selected.id } }" class="ops-button secondary">Xem chi tiết phiếu xuất</RouterLink><p class="module-note">Hoàn thành sau khi shipper giao và đại lý xác nhận nhận hàng.</p></section>
  </div>
</template>
<style scoped>
.retailer-tracking-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:350px;padding:32px;background:#fff;border:1px solid #e2e8f0;border-radius:16px;color:#64748b;text-align:center}.retailer-tracking-empty h2{color:#0f172a}.retailer-tracking-empty p{font-size:14px;line-height:1.7}.retailer-tracking-grid{display:grid;grid-template-columns:minmax(260px,1fr) minmax(0,2fr);gap:20px}.retailer-order-picker{padding:20px;align-self:start}.retailer-order-picker h2{margin:0 0 16px}.retailer-order-picker>button{width:100%;display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:76px;text-align:left;background:white;color:#0f172a;padding:14px 10px;border:1px solid #e2e8f0;border-radius:10px;margin-top:10px;font:inherit;font-size:13px}.retailer-order-picker>button.selected{border-color:#6ee7b7;background:#ecfdf5}.retailer-order-picker small{display:block;font-size:12px;margin-top:5px}.retailer-progress{padding:28px}.retailer-progress-heading{display:flex;align-items:center;justify-content:space-between;gap:12px}.retailer-progress-heading p{font-size:13px;font-weight:700;color:#059669;margin:0 0 5px}.retailer-progress-heading h2{margin:0}.retailer-progress-list{padding:8px 0;margin:24px 0;list-style:none}.retailer-progress-list li{display:flex;align-items:flex-start;gap:16px;min-height:68px;position:relative;color:#64748b}.retailer-progress-list li:not(:last-child)::after{content:'';position:absolute;left:15px;top:32px;bottom:0;width:2px;background:#e2e8f0}.retailer-progress-list li.complete::after{background:#059669}.retailer-progress-list li>span{position:relative;z-index:1;display:grid;place-items:center;flex-shrink:0;width:32px;height:32px;border:1px solid #cbd5e1;border-radius:50%;font-size:13px;background:#fff}.retailer-progress-list li.complete>span{background:#059669;border-color:#059669;color:white}.retailer-progress-list li.current>span{border:2px solid #059669;color:#047857;background:#ecfdf5;box-shadow:0 0 0 4px #d1fae5}.retailer-progress-list b{display:block;font-size:14px;padding-top:5px}.retailer-progress-list .current b{color:#047857}.retailer-progress-list small{display:block;font-size:12px;margin-top:4px}.retailer-progress-summary{border-top:1px solid #e2e8f0;padding-top:12px;margin-bottom:24px}.retailer-progress-summary p{display:flex;justify-content:space-between;gap:12px;font-size:14px;line-height:1.7}.retailer-progress-summary span{color:#64748b}.retailer-progress .module-note{margin-top:20px;line-height:1.8}
@media(max-width:760px){.retailer-tracking-grid{grid-template-columns:1fr}.retailer-progress{padding:20px}.retailer-progress-heading{align-items:flex-start;flex-wrap:wrap}.retailer-progress-summary p{flex-direction:column;gap:2px}}
</style>
