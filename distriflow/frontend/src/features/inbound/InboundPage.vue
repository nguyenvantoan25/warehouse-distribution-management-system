<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { Plus, RefreshCw } from 'lucide-vue-next'
import { can } from '../../app/access'
import type { StockDocument } from '../../shared/types/documents'
import { getInbounds, inboundCommand } from './api'
import SupplierInboundEditor from './SupplierInboundEditor.vue'
import DocumentList from '../../shared/components/DocumentList.vue'
import StatusBadge from '../../shared/components/StatusBadge.vue'
const documents = ref<StockDocument[]>([]); const selectedId = ref(''); const selected = computed(() => documents.value.find(doc => doc.id === selectedId.value))
const loading = ref(true); const busy = ref(false); const notice = ref(''); const creating = ref(false)
const good = ref<Record<string, number>>({}); const quarantined = ref<Record<string, number>>({}); const note = ref('')
watch(selected, doc => { good.value = Object.fromEntries(doc?.lines.map(line => [line.id, line.quantity]) ?? []); quarantined.value = Object.fromEntries(doc?.lines.map(line => [line.id, 0]) ?? []); note.value = '' })
async function load() {
  loading.value = true
  try { documents.value = await getInbounds(); if (!documents.value.some(doc => doc.id === selectedId.value)) selectedId.value = documents.value[0]?.id ?? '' }
  catch (e) { notice.value = e instanceof Error ? e.message : 'Không thể tải yêu cầu' }
  finally { loading.value = false }
}
async function perform(action: 'review' | 'receive' | 'putaway', accepted = true) {
  if (!selected.value || busy.value) return
  busy.value = true; notice.value = ''
  const payload = { version: selected.value.version, ...(action === 'review' ? { accepted, note: note.value } : action === 'receive' ? { note: note.value, lines: selected.value.lines.map(line => ({ line_id: line.id, good: Number(good.value[line.id]), quarantined: Number(quarantined.value[line.id]) })) } : {}) }
  try { await inboundCommand(selected.value.id, action, payload); await load(); notice.value = action === 'putaway' ? 'Đã nhập kho và tự xếp hàng vào vị trí trống.' : 'Đã cập nhật yêu cầu nhập kho.' }
  catch (e) { notice.value = e instanceof Error ? e.message : 'Chưa xác định kết quả; hãy tải lại.' }
  finally { busy.value = false }
}
async function saved(id: string) { creating.value = false; selectedId.value = id; await load(); notice.value = 'Đã gửi yêu cầu nhập.' }
onMounted(load)
</script>
<template><div class="ops-page-heading"><div><h1>Nhập kho</h1><p>{{ can('inbound.create') ? 'Gửi yêu cầu nhập theo mặt hàng được kho cấp mã. Số lượng tính bằng Thùng.' : 'Tiếp nhận phiếu từ nhà cung cấp, duyệt, kiểm nhận và ghi nhận vị trí lưu kho.' }}</p></div><div class="ops-actions"><button class="ops-button secondary" :disabled="loading || busy" @click="load"><RefreshCw :size="15"/> Làm mới</button><button v-if="can('inbound.create')" class="ops-button" @click="creating = true"><Plus :size="16"/> Tạo yêu cầu nhập</button></div></div><p v-if="notice" class="ops-alert" role="status">{{ notice }}</p><p v-if="loading" class="ops-loading">Đang tải yêu cầu nhập…</p><template v-else><DocumentList :documents="documents" :selected-id="selectedId" @select="selectedId = $event"/>
<section v-if="selected" class="ops-panel module-detail"><div class="ops-panel-heading"><div><h2>{{ selected.code }}</h2><p class="df-subtitle">{{ selected.supplierName }} → {{ selected.ownerName }} · {{ selected.warehouseName }}</p></div><StatusBadge :status="selected.status"/></div><div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>SKU</th><th>Đơn vị</th><th>Kế hoạch</th><th>Đạt</th><th>Cách ly</th><th>Vị trí đã xếp</th></tr></thead><tbody><tr v-for="line in selected.lines" :key="line.id"><td>{{ line.skuCode }} · {{ line.skuName }}</td><td>{{ line.unit }}</td><td>{{ line.quantity }}</td><td><input v-if="can('inbound.manage') && selected.status === 'approved'" v-model.number="good[line.id]" :aria-label="`Lượng đạt ${line.skuCode}`" type="number" min="0" :max="line.quantity" class="module-quantity"/><template v-else>{{ line.good ?? 0 }}</template></td><td><input v-if="can('inbound.manage') && selected.status === 'approved'" v-model.number="quarantined[line.id]" :aria-label="`Lượng cách ly ${line.skuCode}`" type="number" min="0" :max="line.quantity" class="module-quantity"/><template v-else>{{ line.quarantined ?? 0 }}</template></td><td><template v-if="line.locations?.length"><div v-for="place in line.locations" :key="place.code">{{ place.code }} · {{ place.quantity }} Thùng<span v-if="place.quarantined"> (cách ly: {{ place.quarantined }})</span></div></template><template v-else>{{ line.locationCode || 'Chưa xếp' }}</template></td></tr></tbody></table></div>
<div v-if="can('inbound.manage')" class="module-workflow"><label v-if="['submitted','approved'].includes(selected.status)">Ghi chú / lý do chênh lệch<textarea v-model="note" maxlength="1000" placeholder="Bắt buộc khi từ chối hoặc có hàng thiếu/cách ly"/></label><p v-if="selected.status === 'received'" class="module-note">Hệ thống tự xếp đúng tầng theo cấp sản phẩm, chia số Thùng theo sức chứa từng vị trí (500–900 Thùng). Nếu thiếu vị trí, phiếu chưa ghi tăng tồn. <RouterLink to="/admin/inventory" class="ops-text-link">Kiểm tra bản đồ vị trí trong Tồn kho</RouterLink>.</p><div class="ops-actions"><template v-if="selected.status === 'submitted'"><button class="ops-button" :disabled="busy" @click="perform('review')">Duyệt nhập</button><button class="ops-button secondary" :disabled="busy || !note.trim()" @click="perform('review',false)">Từ chối</button></template><button v-if="selected.status === 'approved'" class="ops-button" :disabled="busy" @click="perform('receive')">Ghi nhận kiểm nhận</button><button v-if="selected.status === 'received'" class="ops-button" :disabled="busy" @click="perform('putaway')">Xác nhận nhập kho & tự xếp vị trí</button></div></div><p v-if="selected.note" class="module-note module-pad">Ghi chú: {{ selected.note }}</p></section></template><SupplierInboundEditor v-if="creating && can('inbound.create')" @close="creating = false" @saved="saved"/></template>
