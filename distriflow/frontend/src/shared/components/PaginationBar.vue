<script setup lang="ts">
import { computed } from 'vue'
const props = withDefaults(defineProps<{ page: number; pageSize: number; total: number; label?: string; disabled?: boolean }>(), { label: 'Danh sách', disabled: false })
const emit = defineEmits<{ 'update:page': [value: number]; 'update:pageSize': [value: number] }>()
const pages = computed(() => Math.max(1, Math.ceil(props.total / props.pageSize)))
const current = computed(() => Math.min(Math.max(1, props.page), pages.value))
const start = computed(() => props.total ? (current.value - 1) * props.pageSize + 1 : 0)
</script>
<template>
  <nav class="df-pagination" :aria-label="`Phân trang ${label}`">
    <span aria-live="polite">{{ start }}–{{ Math.min(current * pageSize, total) }} / {{ total }} kết quả</span>
    <div class="df-pagination-controls">
      <label>Số dòng/trang<select :value="pageSize" :disabled="disabled" :aria-label="`Số dòng mỗi trang ${label}`" @change="emit('update:pageSize', Number(($event.target as HTMLSelectElement).value))"><option :value="10">10</option><option :value="20">20</option><option :value="50">50</option></select></label>
      <button type="button" :disabled="disabled || current <= 1" :aria-label="`Trang trước ${label}`" @click="emit('update:page', current - 1)">Trước</button>
      <span>Trang {{ current }} / {{ pages }}</span>
      <button type="button" :disabled="disabled || current >= pages" :aria-label="`Trang tiếp theo ${label}`" @click="emit('update:page', current + 1)">Sau</button>
    </div>
  </nav>
</template>
<style scoped>
.df-pagination{position:static;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:16px;color:#64748b;font-size:13px;border-top:1px solid #e2e8f0;background:transparent;width:100%;transform:none;text-align:left}
.df-pagination-controls,.df-pagination label{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.df-pagination label{margin:0;font-size:13px;font-weight:500}.df-pagination select{width:66px;margin:0;min-height:38px;padding:4px 10px;border:1px solid #dce3ec;border-radius:7px;background:white;font:inherit}.df-pagination button{width:auto;min-height:40px;margin:0;padding:8px 12px;background:#fff;border:1px solid #dce3ec;border-radius:7px;color:#334155;font:inherit;box-shadow:none}.df-pagination button:disabled{opacity:.4;cursor:not-allowed}.df-pagination button:not(:disabled):hover{background:#f0f9ff}.df-pagination-controls>span{white-space:nowrap}
@media(max-width:600px){.df-pagination{padding:12px;gap:10px}.df-pagination-controls{gap:8px;width:100%}.df-pagination label{flex:1 1 100%}.df-pagination-controls button{min-height:44px}}
</style>
