<script setup lang="ts">
import type { StockDocument } from '../types/documents'
import { computed, ref, watch } from 'vue'
import StatusBadge from './StatusBadge.vue'
const props = defineProps<{ documents: StockDocument[]; selectedId: string }>()
const emit = defineEmits<{ select: [id: string] }>()
import PaginationBar from '../components/PaginationBar.vue'
import { usePagination } from '../composables/usePagination'
const search = ref(''), status = ref('')
const labels: Record<string,string> = { submitted:'Chờ duyệt', approved:'Đã duyệt', received:'Đã kiểm nhận', stocked:'Đã nhập kho', rejected:'Đã từ chối', picked:'Đã soạn hàng', packed:'Đã đóng kiện', handed_over:'Đang giao', destination_arrived:'Đã đến đại lý', delivered:'Chờ đại lý xác nhận', completed:'Hoàn thành', cancelled:'Đã hủy' }
const statuses = computed(() => [...new Set(props.documents.map(doc => doc.status))])
const filtered = computed(() => {
  const term = search.value.trim().toLocaleLowerCase('vi')
  return props.documents.filter(doc => (!status.value || doc.status === status.value) && (!term || [doc.code,doc.ownerName,doc.supplierName,...doc.lines.flatMap(line => [line.skuCode,line.skuName])].join(' ').toLocaleLowerCase('vi').includes(term)))
})
const { items: pagedDocuments, page: documentPage, pageSize: documentSize } = usePagination(() => filtered.value)
watch([search,status], () => { documentPage.value = 1 })
watch(() => props.selectedId, id => {
  const index = filtered.value.findIndex(doc => doc.id === id)
  if (index >= 0) documentPage.value = Math.floor(index / documentSize.value) + 1
}, { immediate: true })
</script>
<template><section class="ops-panel"><div class="ops-panel-heading"><h2>Danh sách yêu cầu ({{ documents.length }})</h2><div class="document-filters"><input v-model="search" type="search" aria-label="Tìm phiếu kho" placeholder="Tìm mã phiếu, đối tác, SKU…"/><select v-model="status" aria-label="Lọc trạng thái phiếu kho"><option value="">Tất cả trạng thái</option><option v-for="item in statuses" :key="item" :value="item">{{ labels[item] ?? item }}</option></select></div></div><div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>Mã yêu cầu</th><th>Đối tác</th><th>Trạng thái</th><th>Tạo lúc</th></tr></thead><tbody><tr v-for="doc in pagedDocuments" :key="doc.id" :class="{ 'row-selected': selectedId === doc.id }"><td><button class="module-code-button" @click="emit('select',doc.id)">{{ doc.code }}</button></td><td>{{ doc.supplierName || doc.ownerName }}</td><td><StatusBadge :status="doc.status"/></td><td>{{ new Date(doc.createdAt).toLocaleString('vi-VN') }}</td></tr><tr v-if="!filtered.length"><td colspan="4" class="ops-empty">{{ documents.length ? 'Không có phiếu phù hợp bộ lọc.' : 'Chưa có yêu cầu trong phạm vi được cấp.' }}</td></tr></tbody></table></div><PaginationBar v-model:page="documentPage" v-model:page-size="documentSize" :total="filtered.length" label="yêu cầu"/></section></template>

<style scoped>
.ops-panel-heading{display:grid;grid-template-columns:minmax(180px,1fr) minmax(0,560px);align-items:center;gap:16px;padding:16px 20px}
.ops-panel-heading h2{margin:0;line-height:1.5}
.document-filters{display:grid;grid-template-columns:minmax(0,1fr) 210px;align-items:center;gap:12px;min-width:0;width:100%}
.document-filters input,.document-filters select{display:block;box-sizing:border-box;width:100%;min-width:0;height:44px;min-height:44px;margin:0;border:1px solid var(--color-border,#e2e8f0);border-radius:8px;padding:0 12px;background:white;color:var(--color-text,#172b3a);font-size:14px}
.document-filters select{padding-right:30px}
@media(max-width:1100px){.ops-panel-heading{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){.ops-panel-heading{padding:16px}.document-filters{grid-template-columns:minmax(0,1fr)}}
</style>
