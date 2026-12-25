<script setup lang="ts">
import { computed } from 'vue'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { paginationRange } from '../composables/paginationRange'

const props = withDefaults(defineProps<{ page: number; pageSize: number; total: number; label?: string; disabled?: boolean }>(), { label: 'Danh sách', disabled: false })
const emit = defineEmits<{ 'update:page': [value: number]; 'update:pageSize': [value: number] }>()
const pages = computed(() => Math.max(1, Math.ceil(props.total / props.pageSize)))
const current = computed(() => Math.min(Math.max(1, props.page), pages.value))
const start = computed(() => (current.value - 1) * props.pageSize + 1)
const links = computed(() => paginationRange(current.value, pages.value))
function go(page: number) {
  if (!props.disabled && page >= 1 && page <= pages.value && page !== current.value) emit('update:page', page)
}
</script>

<template>
  <nav v-if="total > 0" class="df-pagination" :aria-label="`Phân trang ${label}`" :aria-busy="disabled || undefined">
    <div class="df-pagination-inner">
      <span class="df-pagination-summary" aria-live="polite"><strong>{{ start }}–{{ Math.min(current * pageSize, total) }}</strong> / {{ total.toLocaleString('vi-VN') }} kết quả</span>
      <div class="df-pagination-controls">
        <label class="df-pagination-size"><span>Số dòng</span><select :value="pageSize" :disabled="disabled" :aria-label="`Số dòng mỗi trang ${label}`" @change="emit('update:pageSize', Number(($event.target as HTMLSelectElement).value))"><option :value="10">10</option><option :value="20">20</option><option :value="50">50</option></select></label>
        <div v-if="pages > 1" class="df-pagination-pages">
          <button type="button" :disabled="disabled || current <= 1" :aria-label="`Trang trước ${label}`" title="Trang trước" @click="go(current - 1)"><ChevronLeft :size="17" aria-hidden="true"/></button>
          <div class="df-pagination-numbers">
            <template v-for="(link, index) in links" :key="index">
              <span v-if="link === null" class="df-pagination-ellipsis" aria-hidden="true">…</span>
              <button v-else type="button" :aria-label="`Trang ${link} ${label}`" :aria-current="link === current ? 'page' : undefined" :disabled="disabled" @click="go(link)">{{ link }}</button>
            </template>
          </div>
          <span class="df-pagination-compact">Trang <strong>{{ current }}</strong> / {{ pages }}</span>
          <button type="button" :disabled="disabled || current >= pages" :aria-label="`Trang tiếp theo ${label}`" title="Trang tiếp theo" @click="go(current + 1)"><ChevronRight :size="17" aria-hidden="true"/></button>
        </div>
      </div>
    </div>
  </nav>
</template>

<style scoped>
.df-pagination{container-type:inline-size;display:block;position:static;width:100%;min-width:0;padding:12px 16px;border-top:1px solid var(--color-border,#e2e8f0);background:transparent;color:var(--color-text-muted,#64748b);font-size:13px;transform:none;text-align:left;box-sizing:border-box}
.df-pagination-inner{display:flex;align-items:center;justify-content:space-between;gap:16px;min-width:0}
.df-pagination-summary{white-space:nowrap;font-variant-numeric:tabular-nums}.df-pagination-summary strong{font-weight:600;color:var(--color-text,#172b3a)}
.df-pagination-controls,.df-pagination-pages,.df-pagination-numbers{display:flex;align-items:center;gap:4px;min-width:0}.df-pagination-controls{gap:20px}.df-pagination .df-pagination-size{display:flex;align-items:center;gap:8px;margin:0;font-size:13px;font-weight:400;white-space:nowrap}
.df-pagination select{width:64px;min-height:36px;margin:0;padding:4px 8px;border:1px solid var(--color-border,#e2e8f0);border-radius:8px;background:#fff;color:var(--color-text,#172b3a);font:inherit;box-shadow:none}
.df-pagination button{display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;width:auto;min-width:36px;height:36px;min-height:36px;margin:0;padding:0 8px;border:1px solid transparent;border-radius:8px;background:transparent;color:#475569;font:inherit;font-variant-numeric:tabular-nums;box-shadow:none;cursor:pointer}
.df-pagination button:not(:disabled):hover{background:#edf8f8;color:#066571}.df-pagination button[aria-current=page]{background:var(--color-primary,#087f8c);color:#fff;font-weight:600}.df-pagination button[aria-current=page]:hover{background:#066571;color:#fff}.df-pagination button:disabled{opacity:.4;cursor:not-allowed}.df-pagination button:focus-visible,.df-pagination select:focus-visible{outline:3px solid #087f8c;outline-offset:2px}.df-pagination-ellipsis{display:inline-flex;align-items:center;justify-content:center;width:24px}.df-pagination-compact{display:none;white-space:nowrap;font-variant-numeric:tabular-nums}
@container(max-width:780px){.df-pagination-numbers{display:none}.df-pagination-compact{display:inline;padding:0 8px}.df-pagination-controls{gap:16px}}
@container(max-width:600px){.df-pagination-inner{flex-wrap:wrap;gap:10px}.df-pagination-controls{width:100%;justify-content:space-between;gap:8px}.df-pagination button{min-width:40px;min-height:40px;height:40px}.df-pagination select{min-height:40px}.df-pagination-compact{padding:0 4px}}
@container(max-width:340px){.df-pagination-size>span{display:none}.df-pagination-compact{font-size:12px;padding:0}}
@media(pointer:coarse){.df-pagination button{min-width:44px;min-height:44px;height:44px}.df-pagination select{min-height:44px}}
</style>
