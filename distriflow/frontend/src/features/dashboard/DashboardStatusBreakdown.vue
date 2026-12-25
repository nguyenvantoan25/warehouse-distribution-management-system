<script setup lang="ts">
import { computed } from 'vue'
import type { Task } from '../../shared/types/domain'
import { countStatuses } from './dashboard-metrics'
const props = defineProps<{ tasks: Task[] }>()
const groups = computed(() => countStatuses(props.tasks))
</script>

<template>
  <section class="ops-panel status-breakdown" aria-label="Trạng thái phiếu bàn giao">
    <header><h2>Trạng thái bàn giao</h2><span>{{ tasks.length.toLocaleString('vi-VN') }} phiếu</span></header>
    <div class="status-bars">
      <RouterLink v-for="group in groups" :key="group.status" :to="`/admin/handovers?status=${group.status}`" class="status-row">
        <div><span><i :style="{ background: group.color }"/>{{ group.label }}</span><b>{{ group.count.toLocaleString('vi-VN') }}</b></div>
        <span class="status-track" aria-hidden="true"><i :style="{ width: `${tasks.length ? group.count / tasks.length * 100 : 0}%`, background: group.color }"/></span>
      </RouterLink>
    </div>
  </section>
</template>

<style scoped>
.status-breakdown{min-width:0;padding:20px 22px}.status-breakdown header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:22px}.status-breakdown h2{font-size:17px;letter-spacing:-.025em;margin:0}.status-breakdown header>span{font-size:12px;color:#64748b;white-space:nowrap}.status-bars{display:grid;gap:20px}.status-row{display:grid;gap:9px;text-decoration:none;color:#3b5063}.status-row>div{display:flex;justify-content:space-between;gap:12px;font-size:12px}.status-row>div>span{display:flex;align-items:center;gap:8px}.status-row>div i{height:7px;width:7px;border-radius:50%;flex-shrink:0}.status-row b{font-size:13px;color:#172b3a;font-variant-numeric:tabular-nums}.status-track{height:5px;border-radius:4px;background:#edf2f6;overflow:hidden}.status-track>i{display:block;height:100%;border-radius:4px}.status-row:hover>div>span{text-decoration:underline}.status-row:focus-visible{outline:3px solid #087f8c;outline-offset:4px}@media(max-width:480px){.status-breakdown{padding:16px}}
</style>
