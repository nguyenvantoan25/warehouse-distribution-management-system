<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUpRight, CheckCircle2, Clock3, AlertCircle } from 'lucide-vue-next'
import type { Task } from '../../shared/types/domain'
import { warehouseQueue } from './dashboard-metrics'
const props = defineProps<{ tasks: Task[] }>()
const queue = computed(() => warehouseQueue(props.tasks))
</script>

<template>
  <section class="ops-panel work-queue" aria-label="Công việc tại kho">
    <header><div><h2>Cần xử lý tại kho</h2><span>Ưu tiên xác nhận và phân công</span></div><b class="queue-count">{{ queue.length.toLocaleString('vi-VN') }}</b></header>
    <div v-if="!queue.length" class="queue-empty"><CheckCircle2 :size="30"/><b>Không có phiếu chờ xử lý tại kho</b></div>
    <div v-else class="queue-items">
      <RouterLink v-for="item in queue.slice(0,5)" :key="item.task.id" :to="`/admin/handovers/${item.task.id}`" class="queue-item">
        <span class="queue-icon" :class="{ urgent: item.priority < 2 }"><component :is="item.priority < 2 ? AlertCircle : Clock3" :size="18"/></span>
        <span class="queue-label"><b>{{ item.task.code }}</b><small>{{ item.label }}</small></span>
        <span class="queue-packages">{{ item.task.packages.length.toLocaleString('vi-VN') }} kiện</span><ArrowUpRight :size="16" aria-hidden="true"/>
      </RouterLink>
    </div>
    <footer><RouterLink to="/admin/handovers">Mở danh sách bàn giao <ArrowUpRight :size="15"/></RouterLink><span v-if="queue.length > 5">Hiện 5 / {{ queue.length }} phiếu</span></footer>
  </section>
</template>

<style scoped>
.work-queue{display:flex;flex-direction:column;min-width:0;overflow:hidden}.work-queue header{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:20px 22px;border-bottom:1px solid var(--color-border,#e2e8f0)}.work-queue h2{margin:0;font-size:17px;letter-spacing:-.025em}.work-queue header span{display:block;font-size:12px;color:#64748b;margin-top:5px}.queue-count{min-width:36px;text-align:center;padding:7px 10px;border-radius:9px;background:#fff4e5;color:#a25a06;font-size:16px}.queue-items{padding:4px 22px;flex:1}.queue-item{display:flex;align-items:center;gap:12px;padding:14px 0;border-bottom:1px solid #edf1f5;color:#263c4e;text-decoration:none}.queue-item:last-child{border-bottom:0}.queue-icon{display:grid;place-items:center;width:36px;height:36px;border-radius:10px;background:#eaf5f6;color:#087f8c;flex-shrink:0}.queue-icon.urgent{background:#fff4e5;color:#a25a06}.queue-label{display:grid;gap:4px;min-width:0;flex:1}.queue-label b{font-size:13px;overflow-wrap:anywhere}.queue-label small{font-size:12px;color:#64748b}.queue-packages{font-size:12px;color:#64748b;white-space:nowrap}.queue-item>svg{color:#8796a8;flex-shrink:0}.queue-empty{display:grid;justify-items:center;align-content:center;gap:12px;min-height:220px;flex:1;color:#087f8c;padding:24px;text-align:center}.queue-empty b{font-size:13px;color:#64748b}.work-queue footer{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:14px 22px;border-top:1px solid #edf1f5;font-size:12px;color:#64748b}.work-queue footer a{display:flex;align-items:center;gap:6px;color:#087f8c;text-decoration:none;font-weight:600}.queue-item:hover .queue-label b{text-decoration:underline}.work-queue a:focus-visible{outline:3px solid #087f8c;outline-offset:2px}@media(max-width:480px){.work-queue header,.work-queue footer{padding:16px}.queue-items{padding:0 16px}.queue-item{gap:9px}.queue-packages{display:none}}
</style>
