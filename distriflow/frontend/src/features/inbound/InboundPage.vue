<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { computed, ref, onMounted, watch } from 'vue'
import { Plus, RefreshCw } from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import { can } from '../../app/access'
import type { StockDocument } from '../../shared/types/documents'
import { getInbounds, inboundCommand } from './api'
import SupplierInboundEditor from './SupplierInboundEditor.vue'
import CartonPanel from '../inventory/CartonPanel.vue'
import DocumentList from '../../shared/components/DocumentList.vue'
import StockDocumentDialog from '../../shared/components/StockDocumentDialog.vue'
import StatusBadge from '../../shared/components/StatusBadge.vue'
const route = useRoute()
const router = useRouter()
const loadError = ref('')
async function closeDetail() {
  if (busy.value || scanBusy.value) return
  if (inboundDirty() && !await confirmAction('Bỏ các thay đổi chưa lưu của phiếu nhập?')) return
  selectedId.value = ''
  if (route.query.request) { const query = { ...route.query }; delete query.request; await router.replace({ query }) }
}

const documents = ref<StockDocument[]>([]); const selectedId = ref(typeof route.query.request === 'string' ? route.query.request : ''); const selected = computed(() => documents.value.find(doc => doc.id === selectedId.value))
const loading = ref(true); const busy = ref(false); const notice = useNotice(); const creating = ref(false)
const scanBusy = ref(false)
function updateDocument(doc: StockDocument) { documents.value = documents.value.map(item => item.id === doc.id ? doc : item) }
const good = ref<Record<string, number>>({}); const quarantined = ref<Record<string, number>>({}); const note = ref('')
watch([() => selected.value?.id, () => selected.value?.version], () => { const doc = selected.value; good.value = Object.fromEntries(doc?.lines.map(line => [line.id, doc.cartonTracking ? line.scannedGood ?? 0 : line.quantity]) ?? []); quarantined.value = Object.fromEntries(doc?.lines.map(line => [line.id, doc.cartonTracking ? line.scannedQuarantined ?? 0 : 0]) ?? []) })
watch(() => selected.value?.id, () => { note.value = '' })
function inboundDirty() { return !!note.value.trim() || (!selected.value?.cartonTracking && !!selected.value?.lines.some(line => good.value[line.id] !== line.quantity || quarantined.value[line.id] !== 0)) }
async function load(silent: unknown = false) {
  silent = silent === true;
  if (!silent && !documents.value.length) loading.value = true
  try { const result = await getInbounds(); documents.value = result; loadError.value = ''; if (selectedId.value && !result.some(doc => doc.id === selectedId.value)) { selectedId.value = ''; notice.value = 'Phiếu không còn trong phạm vi truy cập.' } }
  catch (e) { loadError.value = e instanceof Error ? e.message : 'Không thể tải yêu cầu' }
  finally { loading.value = false }
}
async function perform(action: 'review' | 'receive' | 'putaway', accepted = true) {
  if (!selected.value || busy.value || scanBusy.value || loadError.value) return
  busy.value = true; notice.value = ''
  const payload = { version: selected.value.version, ...(action === 'review' ? { accepted, note: note.value } : action === 'receive' ? { note: note.value, lines: selected.value.lines.map(line => ({ line_id: line.id, good: Number(good.value[line.id]), quarantined: Number(quarantined.value[line.id]) })) } : {}) }
  try { updateDocument(await inboundCommand(selected.value.id, action, payload)); note.value = ''; notice.value = action === 'putaway' ? 'Đã nhập kho và tự xếp hàng vào vị trí trống.' : 'Đã cập nhật yêu cầu nhập kho.' }
  catch (e) { notice.value = e instanceof Error ? e.message : 'Chưa xác định kết quả; hãy tải lại.' }
  finally { busy.value = false }
}
function openDetail(id: string) { notice.value = ''; selectedId.value = id }
async function saved(id: string) { creating.value = false; selectedId.value = id; await load(); notice.value = 'Đã gửi yêu cầu nhập.' }
watch(() => route.query.request, id => { if (typeof id === 'string') selectedId.value = id })
onMounted(load)
import { confirmAction } from '../../shared/feedback/confirm'
import { useNotice } from '../../shared/feedback/notifications'
useLiveRefresh(['inbound'], () => load(true), () => loading.value || busy.value || scanBusy.value || creating.value || inboundDirty())
</script>
<template><div class="ops-page-heading"><div><h1>Nhập kho</h1></div><div class="ops-actions"><button class="ops-button secondary" :disabled="loading || busy" @click="load"><RefreshCw :size="15"/> Làm mới</button><button v-if="can('inbound.create')" class="ops-button" @click="creating = true"><Plus :size="16"/> Tạo yêu cầu nhập</button></div></div><p v-if="loadError" class="ops-alert error" role="alert">{{ loadError }} <button class="ops-text-link" @click="load">Thử lại</button></p><p v-if="notice && !selected" class="ops-alert" role="status">{{ notice }}</p><p v-if="loading" class="ops-loading">Đang tải yêu cầu nhập…</p><template v-if="!loading"><DocumentList v-if="!loadError || documents.length" :documents="documents" :selected-id="selectedId" @select="openDetail"/>
<StockDocumentDialog v-if="selected" :title="'Phiếu nhập · ' + selected.code" :busy="busy || scanBusy" @close="closeDetail"><p v-if="notice" class="ops-alert" role="status">{{ notice }}</p><p v-if="loadError" class="ops-alert error" role="alert">{{ loadError }}</p><section class="ops-panel module-detail"><div class="ops-panel-heading"><div><h2>{{ selected.code }}</h2><p class="df-subtitle">{{ selected.supplierName }} → {{ selected.ownerName }} · {{ selected.warehouseName }}</p></div><StatusBadge :status="selected.status"/></div><div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>SKU</th><th>Đơn vị</th><th>Kế hoạch</th><th>Đạt</th><th>Cách ly</th><th>Vị trí đã xếp</th></tr></thead><tbody><tr v-for="line in selected.lines" :key="line.id"><td>{{ line.skuCode }} · {{ line.skuName }}</td><td>{{ line.unit }}</td><td>{{ line.quantity }}</td><td><input v-if="can('inbound.manage') && selected.status === 'approved'" v-model.number="good[line.id]" :readonly="selected.cartonTracking" :aria-label="`Lượng đạt ${line.skuCode}`" type="number" min="0" :max="line.quantity" class="module-quantity"/><template v-else>{{ line.good ?? 0 }}</template></td><td><input v-if="can('inbound.manage') && selected.status === 'approved'" v-model.number="quarantined[line.id]" :readonly="selected.cartonTracking" :aria-label="`Lượng cách ly ${line.skuCode}`" type="number" min="0" :max="line.quantity" class="module-quantity"/><template v-else>{{ line.quarantined ?? 0 }}</template></td><td><template v-if="line.locations?.length"><div v-for="place in line.locations" :key="place.code">{{ place.code }} · {{ place.quantity }} Thùng<span v-if="place.quarantined"> (cách ly: {{ place.quarantined }})</span></div></template><template v-else>{{ line.locationCode || 'Chưa xếp' }}</template></td></tr></tbody></table></div>
<CartonPanel v-if="selected.cartonTracking" :key="selected.id" :document="selected" kind="inbound" read-only @updated="updateDocument" @busy="scanBusy = $event"/><p v-else class="module-note module-pad">Phiếu cũ chưa quản lý mã riêng từng Thùng.</p><p v-if="selected.note" class="module-note module-pad">Ghi chú: {{ selected.note }}</p><div v-if="can('inbound.manage')" class="module-workflow"><p v-if="busy" role="status" class="module-note">Đang xử lý phiếu…</p><p v-if="selected.status === 'approved' && selected.cartonTracking && (selected.cartonProgress?.scanned ?? 0) !== selected.lines.reduce((n, line) => n + line.quantity, 0)" class="module-note">Cần quét đủ {{ selected.lines.reduce((n, line) => n + line.quantity, 0) }} Thùng trước khi chuyển bước.</p><label v-if="['submitted','approved'].includes(selected.status)">Ghi chú / lý do chênh lệch<textarea v-model="note" maxlength="1000" placeholder="Bắt buộc khi từ chối hoặc có hàng thiếu/cách ly"/></label><p v-if="selected.status === 'received'" class="module-note">Mỗi Thùng vào một ô trống đúng tầng. Thiếu ô sẽ chưa tăng tồn. <RouterLink to="/admin/inventory" class="ops-text-link">Xem vị trí</RouterLink>.</p><div class="ops-actions"><template v-if="selected.status === 'submitted'"><button class="ops-button" :disabled="busy || !!loadError" @click="perform('review')">Duyệt nhập</button><button class="ops-button secondary" :disabled="busy || !!loadError || !note.trim()" @click="perform('review',false)">Từ chối</button></template><button v-if="selected.status === 'approved'" class="ops-button" :disabled="busy || !!loadError || scanBusy || (!!selected.cartonTracking && (selected.cartonProgress?.scanned ?? 0) !== selected.lines.reduce((n, line) => n + line.quantity, 0))" @click="perform('receive')">Ghi nhận kiểm nhận</button><button v-if="selected.status === 'received'" class="ops-button" :disabled="busy || !!loadError" @click="perform('putaway')">Xác nhận nhập kho & tự xếp vị trí</button></div></div></section></StockDocumentDialog></template><SupplierInboundEditor v-if="creating && can('inbound.create')" @close="creating = false" @saved="saved"/></template>
