<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { computed, ref, onMounted, watch } from 'vue'
import { Plus, RefreshCw } from 'lucide-vue-next'
import { auth, can } from '../../app/access'
import { useRoute, useRouter } from 'vue-router'
import type { StockDocument } from '../../shared/types/documents'
import { getOutbounds, outboundCommand } from './api'
import RequestEditor from '../../shared/components/RequestEditor.vue'
import DocumentList from '../../shared/components/DocumentList.vue'
import DeliveryProgress from '../../shared/components/DeliveryProgress.vue'
import StockDocumentDialog from '../../shared/components/StockDocumentDialog.vue'
import StatusBadge from '../../shared/components/StatusBadge.vue'
import CartonPanel from '../inventory/CartonPanel.vue'
const route = useRoute()
const router = useRouter()
const loadError = ref('')
async function closeDetail() {
  if (busy.value || scanBusy.value) return
  if (selected.value?.status === 'picked' && !selected.value.cartonTracking && packageCount.value !== 1 && !await confirmAction('Bỏ số kiện đóng gói chưa lưu?')) return
  selectedId.value = ''
  packageCount.value = 1
  if (route.query.request) { const query = { ...route.query }; delete query.request; await router.replace({ query }) }
}

const props = defineProps<{ embedded?: boolean }>()
const isRetailer = computed(() => auth.user?.role === 'RETAILER_OWNER')
const documents = ref<StockDocument[]>([]); const selectedId = ref(typeof route.query.request === 'string' ? route.query.request : ''); const selected = computed(() => documents.value.find(doc => doc.id === selectedId.value))
const scanBusy = ref(false)
function updateDocument(doc: StockDocument) { documents.value = documents.value.map(item => item.id === doc.id ? doc : item) }
const loading = ref(true); const busy = ref(false); const notice = useNotice(); const creating = ref(false); const packageCount = ref(1)
async function load(silent: unknown = false) {
  silent = silent === true;
  if (!silent && !documents.value.length) loading.value = true
  try { const result = await getOutbounds(); documents.value = result; loadError.value = ''; if (selectedId.value && !result.some(doc => doc.id === selectedId.value)) { selectedId.value = ''; notice.value = 'Phiếu không còn trong phạm vi truy cập.' } }
  catch (e) { loadError.value = e instanceof Error ? e.message : 'Không thể tải yêu cầu' }
  finally { loading.value = false }
}
async function perform(action: 'approve' | 'pick' | 'pack' | 'cancel' | 'confirm-receipt') {
  if (!selected.value || busy.value || scanBusy.value || loadError.value) return
  busy.value = true
  if (action === 'cancel' && !await confirmAction('Hủy yêu cầu xuất này? Lượng hàng đang giữ sẽ được giải phóng.')) { busy.value = false; return }
  if (action === 'confirm-receipt' && !await confirmAction('Xác nhận đã kiểm tra và nhận đủ hàng từ shipper? Đơn sẽ chuyển sang Hoàn thành.')) { busy.value = false; return }
  busy.value = true; notice.value = ''
  try { updateDocument(await outboundCommand(selected.value.id, action, { version: selected.value.version, ...(action === 'pack' ? { package_count: selected.value.cartonTracking ? selected.value.lines.reduce((n, line) => n + line.quantity, 0) : Number(packageCount.value) } : {}) })); packageCount.value = 1; notice.value = 'Đã cập nhật yêu cầu xuất kho.' }
  catch (e) { notice.value = e instanceof Error ? e.message : 'Chưa xác định kết quả; hãy tải lại.' }
  finally { busy.value = false }
}
function openDetail(id: string) { notice.value = ''; selectedId.value = id }
async function saved(id: string) { creating.value = false; selectedId.value = id; await load(); notice.value = 'Đã gửi yêu cầu xuất. Hàng chưa được giữ cho tới khi kho duyệt.' }
watch(() => route.query.request, id => { if (typeof id === 'string') selectedId.value = id })
onMounted(load)
import { useNotice } from '../../shared/feedback/notifications'
import { confirmAction } from '../../shared/feedback/confirm'
useLiveRefresh(['outbound'], () => load(true), () => loading.value || busy.value || scanBusy.value || creating.value || (selected.value?.status === 'picked' && !selected.value.cartonTracking && packageCount.value !== 1))
</script>
<template><div class="ops-page-heading"><div><component :is="props.embedded ? 'h2' : 'h1'">{{ isRetailer ? 'Phiếu xuất đã gửi' : 'Yêu cầu xuất kho' }}</component></div><div class="ops-actions"><button class="ops-button secondary" :disabled="loading || busy" @click="load"><RefreshCw :size="15"/> Làm mới</button><button v-if="can('outbound.create')" class="ops-button" @click="creating = true"><Plus :size="16"/> {{ isRetailer ? 'Tạo phiếu xuất' : 'Tạo yêu cầu xuất' }}</button></div></div><p v-if="loadError" class="ops-alert error" role="alert">{{ loadError }} <button class="ops-text-link" @click="load">Thử lại</button></p><p v-if="notice && !selected" class="ops-alert" role="status">{{ notice }}</p><p v-if="loading" class="ops-loading">Đang tải yêu cầu xuất…</p><template v-if="!loading"><DocumentList v-if="!loadError || documents.length" :documents="documents" :selected-id="selectedId" @select="openDetail"/><StockDocumentDialog v-if="selected" :title="'Phiếu xuất · ' + selected.code" :busy="busy || scanBusy" @close="closeDetail"><p v-if="notice" class="ops-alert" role="status">{{ notice }}</p><p v-if="loadError" class="ops-alert error" role="alert">{{ loadError }}</p><section class="ops-panel module-detail"><div class="ops-panel-heading"><div><h2>{{ selected.code }}</h2><p class="df-subtitle">{{ selected.ownerName }} · {{ selected.warehouseName }} · {{ selected.shipperMode === 'OWNER_ASSIGNED' ? 'Chủ hàng chỉ định shipper' : 'DistriFlow điều phối' }}</p></div><StatusBadge :status="selected.status"/></div><div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>SKU</th><th>Tên hàng</th><th>Số lượng</th><th>Đơn vị</th></tr></thead><tbody><tr v-for="line in selected.lines" :key="line.id"><td>{{ line.skuCode }}</td><td>{{ line.skuName }}</td><td>{{ line.quantity }}</td><td>{{ line.unit }}</td></tr></tbody></table></div><CartonPanel v-if="selected.cartonTracking && can('outbound.manage')" :key="selected.id" :document="selected" kind="outbound" @updated="updateDocument" @busy="scanBusy = $event"/><DeliveryProgress v-if="selected.taskId" :delivery="selected.delivery" :status="selected.status"/><p v-if="selected.note" class="module-note module-pad">Ghi chú: {{ selected.note }}</p><div class="module-workflow"><p v-if="busy" role="status" class="module-note">Đang xử lý phiếu…</p><p v-if="selected.status === 'approved' && selected.cartonTracking && (selected.cartonProgress?.scanned ?? 0) !== selected.lines.reduce((n, line) => n + line.quantity, 0)" class="module-note">Cần quét đủ {{ selected.lines.reduce((n, line) => n + line.quantity, 0) }} Thùng trước khi chuyển bước.</p><div v-if="can('outbound.manage') && selected.status === 'picked' && !selected.cartonTracking" class="module-fields"><label>Số kiện đóng gói<input v-model.number="packageCount" type="number" min="1" max="100"/></label></div><div class="ops-actions"><template v-if="can('outbound.manage')"><button v-if="selected.status === 'submitted'" class="ops-button" :disabled="busy || !!loadError" @click="perform('approve')">Duyệt & giữ hàng</button><button v-if="selected.status === 'approved'" class="ops-button" :disabled="busy || !!loadError || scanBusy || (!!selected.cartonTracking && (selected.cartonProgress?.scanned ?? 0) !== selected.lines.reduce((n, line) => n + line.quantity, 0))" @click="perform('pick')">Xác nhận soạn xong</button><button v-if="selected.status === 'picked'" class="ops-button" :disabled="busy || !!loadError || packageCount < 1" @click="perform('pack')">Đóng kiện & tạo nhiệm vụ</button></template><button v-if="can('delivery.receive') && selected.status === 'delivered'" class="ops-button" :disabled="busy || !!loadError" @click="perform('confirm-receipt')">Xác nhận đã nhận hàng</button><button v-if="can('outbound.cancel') && ['submitted','approved'].includes(selected.status)" class="ops-button secondary" :disabled="busy || !!loadError" @click="perform('cancel')">Hủy yêu cầu</button><RouterLink v-if="selected.taskId && can('tasks.read')" class="ops-button secondary" :to="`/admin/handovers/${selected.taskId}`">Xem phiếu bàn giao</RouterLink></div><p v-if="selected.status === 'packed'" class="module-note">Đã đóng kiện; tồn ghi sổ chưa giảm. Chỉ ghi xuất sau khi kho và shipper xác nhận bàn giao.</p><p v-if="selected.status === 'handed_over'" class="module-note">Đã ghi xuất tại kho. Shipper đang giao hàng; đơn chưa hoàn thành.</p></div></section></StockDocumentDialog></template><RequestEditor v-if="creating" kind="outbound" @close="creating = false" @saved="saved"/></template>
