<script setup lang="ts">
import type { StockDocument } from '../types/documents'
import { watch } from 'vue'
import StatusBadge from './StatusBadge.vue'
const props = defineProps<{ documents: StockDocument[]; selectedId: string }>()
const emit = defineEmits<{ select: [id: string] }>()
import PaginationBar from '../components/PaginationBar.vue'
import { usePagination } from '../composables/usePagination'
const { items: pagedDocuments, page: documentPage, pageSize: documentSize } = usePagination(() => props.documents)
watch(() => props.selectedId, id => {
  const index = props.documents.findIndex(doc => doc.id === id)
  if (index >= 0) documentPage.value = Math.floor(index / documentSize.value) + 1
}, { immediate: true })
</script>
<template><section class="ops-panel"><div class="ops-panel-heading"><h2>Danh sách yêu cầu ({{ documents.length }})</h2></div><div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>Mã yêu cầu</th><th>Chủ hàng</th><th>Trạng thái</th><th>Tạo lúc</th></tr></thead><tbody><tr v-for="doc in pagedDocuments" :key="doc.id" :class="{ 'row-selected': selectedId === doc.id }"><td><button class="module-code-button" @click="emit('select',doc.id)">{{ doc.code }}</button></td><td>{{ doc.ownerName }}</td><td><StatusBadge :status="doc.status"/></td><td>{{ new Date(doc.createdAt).toLocaleString('vi-VN') }}</td></tr><tr v-if="!documents.length"><td colspan="4" class="ops-empty">Chưa có yêu cầu trong phạm vi được cấp.</td></tr></tbody></table></div><PaginationBar v-model:page="documentPage" v-model:page-size="documentSize" :total="documents.length" label="yêu cầu"/></section></template>
