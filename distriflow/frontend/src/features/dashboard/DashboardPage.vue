<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { FileText, ArrowRight, Package, Truck, RefreshCw, Clock3, CheckCircle2, ArrowUpRight } from 'lucide-vue-next'
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'
import TaskTable from '../handover/TaskTable.vue'
import FlowChart from './FlowChart.vue'
import DashboardWorkQueue from './DashboardWorkQueue.vue'
import DashboardStatusBreakdown from './DashboardStatusBreakdown.vue'
import { getDashboard, type DashboardData } from './api'

const data = ref<DashboardData | null>(null)
const loading = ref(true); const error = ref('')
const tasks = computed(() => data.value?.tasks ?? [])
const totalPackages = computed(() => tasks.value.reduce((sum, task) => sum + task.packages.length, 0))
const flowTotal = computed(() => data.value?.flow.reduce((sum, day) => sum + day.quantity, 0) ?? 0)
const updatedAt = computed(() => data.value ? new Date(data.value.dataSource.generatedAt).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) : '')
const cards = computed(() => [
  { label: 'Sẵn sàng bàn giao', status: 'ready_for_handover', icon: Package, tone: 'teal' },
  { label: 'Chờ đủ xác nhận', status: 'pending_confirmations', icon: Clock3, tone: 'amber' },
  { label: 'Chờ đại lý xác nhận', status: 'delivered', icon: Truck, tone: 'blue' },
  { label: 'Đơn hoàn thành', status: 'completed', icon: CheckCircle2, tone: 'green' },
].map(card => ({ ...card, count: tasks.value.filter(task => task.status === card.status).length })))

async function refresh() {
  if (loading.value && data.value) return
  loading.value = true; error.value = ''
  try { data.value = await getDashboard() }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không thể tải tổng quan' }
  finally { loading.value = false }
}
onMounted(refresh)
useLiveRefresh(['tasks', 'inventory', 'shippers', 'catalog'], refresh, () => loading.value)
</script>

<template>
  <div class="dashboard" :aria-busy="loading">
    <header class="dashboard-header">
      <div><h2>Tình hình vận hành</h2><p v-if="data">{{ tasks.length.toLocaleString('vi-VN') }} phiếu <span>·</span> {{ totalPackages.toLocaleString('vi-VN') }} kiện trong các phiếu <span>·</span> Cập nhật {{ updatedAt }}</p></div>
      <div class="dashboard-actions"><button class="ops-button secondary" :disabled="loading" @click="refresh"><RefreshCw :size="16" :class="{ spinning: loading }"/> Làm mới</button><RouterLink class="ops-button" to="/admin/handovers"><FileText :size="16"/> Phiếu bàn giao</RouterLink></div>
    </header>
    <div v-if="error" class="ops-alert error dashboard-error" role="alert"><span>{{ error }}<small v-if="data">Đang hiển thị dữ liệu từ lần tải thành công gần nhất.</small></span><button class="ops-button secondary" :disabled="loading" @click="refresh">Thử lại</button></div>
    <div v-if="loading && !data" class="dashboard-loading" role="status"><span>Đang tải dữ liệu vận hành…</span><div class="dashboard-kpis" aria-hidden="true"><div v-for="n in 4" :key="n" class="dashboard-skeleton"/></div></div>
    <template v-if="data">
      <div class="dashboard-kpis" aria-label="Chỉ số bàn giao">
        <RouterLink v-for="card in cards" :key="card.status" :to="`/admin/handovers?status=${card.status}`" class="dashboard-kpi" :class="`kpi-${card.tone}`">
          <div class="kpi-main"><span class="kpi-label">{{ card.label }}</span><strong>{{ card.count.toLocaleString('vi-VN') }}</strong></div>
          <span class="kpi-icon"><component :is="card.icon" :size="22"/></span><span class="kpi-link">Xem phiếu <ArrowUpRight :size="14"/></span>
        </RouterLink>
      </div>
      <div v-if="!tasks.length" class="dashboard-empty" role="status"><CheckCircle2 :size="18"/> Chưa có phiếu bàn giao. Các chỉ số sẽ cập nhật khi có dữ liệu.</div>
      <div class="dashboard-priority-grid"><DashboardWorkQueue :tasks="tasks"/><DashboardStatusBreakdown :tasks="tasks"/></div>
      <section class="ops-panel dashboard-flow" aria-label="Biểu đồ bàn giao 30 ngày">
        <header><div><h2>Luồng bàn giao tại kho</h2><span>30 ngày gần nhất · Theo ngày bàn giao</span></div><div class="flow-total"><b>{{ flowTotal.toLocaleString('vi-VN') }}</b><span>kiện đã bàn giao</span></div></header>
        <FlowChart :flow="data.flow"/>
      </section>
      <section class="ops-panel dashboard-documents" aria-label="Danh sách phiếu tổng quan">
        <header><h2>Phiếu bàn giao</h2><RouterLink to="/admin/handovers">Xem tất cả <ArrowRight :size="15"/></RouterLink></header>
        <TaskTable :tasks="tasks.slice(0,6)"/>
      </section>
    </template>
  </div>
</template>

<style scoped>
.dashboard{display:grid;gap:20px;min-width:0;color:var(--color-text,#172b3a)}.dashboard-header{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:24px;border:1px solid #d5e5e7;border-radius:12px;background:linear-gradient(115deg,#eaf5f6 0%,#fff 75%)}.dashboard-header h2{margin:0;font-size:25px;letter-spacing:-.035em}.dashboard-header p{margin:10px 0 0;color:#64748b;font-size:12px;line-height:1.8}.dashboard-header p>span{padding:0 5px;color:#b1bec9}.dashboard-actions{display:flex;align-items:center;gap:8px;flex-shrink:0}.dashboard-actions .ops-button{min-height:42px;font-size:12px}.dashboard-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.dashboard-kpi{position:relative;display:flex;align-items:flex-start;gap:12px;flex-wrap:wrap;background:white;border:1px solid #dce5eb;border-radius:12px;padding:20px;text-decoration:none;color:inherit;box-shadow:0 4px 14px #183b4705;transition:border-color .15s,box-shadow .15s;--kpi-color:#087f8c;--kpi-bg:#eaf5f6}.dashboard-kpi:hover{border-color:var(--kpi-color);box-shadow:0 6px 20px #183b470c}.kpi-main{flex:1;min-width:0}.kpi-label{display:block;font-size:12px;color:#64748b;line-height:1.6}.dashboard-kpi strong{display:block;font-size:32px;line-height:1.3;letter-spacing:-.04em;margin-top:8px;font-variant-numeric:tabular-nums}.kpi-icon{display:grid;place-items:center;width:42px;height:42px;border-radius:12px;background:var(--kpi-bg);color:var(--kpi-color);flex-shrink:0}.kpi-link{display:flex;align-items:center;gap:6px;flex-basis:100%;font-size:11px;color:var(--kpi-color);margin-top:3px}.kpi-amber{--kpi-color:#a25a06;--kpi-bg:#fff4e5}.kpi-blue{--kpi-color:#2563eb;--kpi-bg:#edf3ff}.kpi-green{--kpi-color:#047857;--kpi-bg:#eaf7f0}.dashboard-priority-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:20px;align-items:stretch}.dashboard-flow{padding:22px;min-width:0;overflow:hidden}.dashboard-flow>header,.dashboard-documents>header{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:18px}.dashboard :is(.dashboard-flow,.dashboard-documents) h2{font-size:17px;margin:0;letter-spacing:-.025em}.dashboard-flow header>div>span{display:block;font-size:12px;color:#64748b;margin-top:6px}.flow-total{text-align:right;flex-shrink:0}.flow-total b{font-size:24px;letter-spacing:-.03em;color:#087f8c}.flow-total span{font-size:11px!important}.dashboard-documents{min-width:0;overflow:hidden}.dashboard-documents>header{padding:20px 22px;margin:0}.dashboard-documents>header>a{display:flex;align-items:center;gap:6px;color:#087f8c;font-size:12px;text-decoration:none}.dashboard-documents :deep(.ops-table){min-width:740px}.dashboard-empty{display:flex;align-items:center;gap:10px;padding:14px 18px;background:#edf7f6;border:1px solid #d4e7e4;border-radius:10px;color:#296b65;font-size:13px}.dashboard-error{display:flex;align-items:center;justify-content:space-between;gap:12px}.dashboard-error small{display:block;margin-top:6px}.dashboard-loading{display:grid;gap:16px;color:#64748b;font-size:13px}.dashboard-skeleton{height:145px;border:1px solid #e2e8f0;border-radius:12px;background:linear-gradient(110deg,#eaf0f4 20%,#f8fafc 40%,#eaf0f4 60%);background-size:200% 100%;animation:shimmer 1.5s linear infinite}.dashboard :is(a,button):focus-visible{outline:3px solid #087f8c;outline-offset:3px}.spinning{animation:spin 1s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}@keyframes shimmer{to{background-position:-200% 0}}
@media(max-width:1150px){.dashboard-header{flex-wrap:wrap}.dashboard-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.dashboard-priority-grid{grid-template-columns:1fr 1fr}.dashboard-kpi{padding:18px}}
@media(max-width:760px){.dashboard-priority-grid{grid-template-columns:1fr}.dashboard-header{padding:20px}.dashboard-header h2{font-size:22px}.dashboard-actions{flex-wrap:wrap}.dashboard-flow{padding:18px}.dashboard-flow>header{align-items:flex-start}.flow-total b{font-size:21px}}
@media(max-width:420px){.dashboard{gap:16px}.dashboard-header{padding:16px}.dashboard-header p>span:last-of-type{display:none}.dashboard-header p{max-width:250px}.dashboard-actions{width:100%}.dashboard-actions .ops-button{flex:1;justify-content:center;padding:10px}.dashboard-kpi{padding:14px;gap:8px}.kpi-icon{width:30px;height:30px;border-radius:8px}.kpi-icon svg{width:17px;height:17px}.kpi-label{font-size:11px}.dashboard-kpi strong{font-size:28px}.dashboard-flow{padding:16px}.dashboard-flow h2{font-size:15px!important}.dashboard-flow header>div>span{font-size:11px}.dashboard-documents>header{padding:16px}.dashboard-error{align-items:flex-start;flex-direction:column}}
@media(prefers-reduced-motion:reduce){.spinning,.dashboard-skeleton{animation:none}}
</style>
