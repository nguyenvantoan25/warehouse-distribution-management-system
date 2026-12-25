<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import QrCamera from './QrCamera.vue'
import { canScanTask, scanIssue } from './scan-rules'
import { api, ApiError } from '../../shared/api/client'
import { getMyTasks, taskCommand } from './api'
import { auth, can, logout } from '../../app/access'
import type { Task } from '../../shared/types/domain'
import DeliveryProgress from '../../shared/components/DeliveryProgress.vue'
import { confirmAction } from '../../shared/feedback/confirm'
import StatusBadge from '../../shared/components/StatusBadge.vue'
import DistriFlowLogo from '../../shared/components/DistriFlowLogo.vue'
import { ClipboardList, QrCode, History, UserRound, RefreshCw } from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const tasks = ref<Task[]>([])
const activeId = ref('')
const active = computed(() => tasks.value.find(task => task.id === activeId.value) ?? null)
const scanCode = ref('')
const scanUncertain = ref(false)
let taskReadGeneration = 0
const message = useNotice()
const busy = ref(false)
const loading = ref(true)
const loadFailed = ref(false)
const tab = ref('Nhiệm vụ')
const tabs = ['Nhiệm vụ', 'Quét mã', 'Lịch sử', 'Tài khoản']
const tabIcons = [ClipboardList, QrCode, History, UserRound]
const allScanned = computed(() => !!active.value?.packages.length && active.value.packages.every(code => active.value!.scannedCodes.includes(code)))
const history = computed(() => tasks.value.filter(task => task.status === 'completed'))
const permissions = { respond: 'tasks.respond', arrive: 'tasks.arrive', scan: 'packages.scan', 'shipper-confirm': 'handover.receive', 'destination-arrive': 'delivery.update', 'delivery-confirm': 'delivery.update' }
async function load(silent: unknown = false) {
  const generation = ++taskReadGeneration
  silent = silent === true;
  if (!silent) loading.value = true
  loadFailed.value = false
  try {
    const latest = await getMyTasks()
    if (generation !== taskReadGeneration) return
    tasks.value = latest
    scanUncertain.value = false
    if (!tasks.value.some(task => task.id === activeId.value)) activeId.value = tasks.value[0]?.id ?? ''
    if (!silent) message.value = ''
  } catch (error) { if (generation === taskReadGeneration) { loadFailed.value = true; message.value = error instanceof Error ? error.message : 'Không thể tải nhiệm vụ' } }
  finally { loading.value = false }
}
async function command(action: keyof typeof permissions, payload: Record<string, unknown> = {}) {
  if (!active.value || busy.value || loadFailed.value || !can(permissions[action])) return
  if (['destination-arrive','delivery-confirm'].includes(action) && !await confirmAction(action === 'destination-arrive' ? 'Xác nhận bạn đã đến điểm nhận của đại lý? Đây là tự khai báo, không phải xác minh GPS.' : 'Xác nhận bạn đã giao đủ hàng cho đại lý? Đơn vẫn chờ đại lý xác nhận nhận hàng.')) return
  taskReadGeneration++
  busy.value = true; message.value = 'Đang kiểm tra với máy chủ…'
  try {
    const task = await taskCommand(active.value.id, action, { version: active.value.version, ...payload })
    tasks.value = tasks.value.map(item => item.id === task.id ? task : item)
    message.value = action === 'scan' ? `Đã đối chiếu kiện ${String(payload.package_code)}.` : task.status === 'pending_confirmations' ? 'Đã xác nhận nhận hàng. Đang chờ kho xác nhận bàn giao.' : 'Máy chủ đã ghi nhận thao tác.'
    if (action === 'scan') scanCode.value = ''
  } catch (error) {
    if (action === 'scan' && (!(error instanceof ApiError) || error.status >= 500 || error.status === 409)) scanUncertain.value = true
    message.value = error instanceof ApiError ? error.message : 'Chưa đồng bộ — hãy tải lại để kiểm tra kết quả.'
  }
  finally { busy.value = false }
}
async function submitScan(value: string) {
  if (busy.value || loadFailed.value || scanUncertain.value || !can('packages.scan')) return
  const issue = scanIssue(value, active.value)
  if (issue) { message.value = issue; return }
  scanCode.value = value.trim()
  await command('scan', { package_code: scanCode.value })
}
watch(activeId, () => { scanCode.value = '' })
async function leave() { await logout(); await router.replace('/login') }
onMounted(load)
import { useNotice } from '../../shared/feedback/notifications'
import NotificationBell from '../../shared/components/NotificationBell.vue'
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
const { items: historyRows, page: historyPage, pageSize: historySize } = usePagination(history)
const { items: taskRows, page: taskPage, pageSize: taskSize } = usePagination(tasks)
watch([taskPage, taskSize], () => { const target = typeof route.query.task === 'string' ? route.query.task : ''; activeId.value = taskRows.value.some(t => t.id === target) ? target : taskRows.value[0]?.id ?? '' })
const openedTaskLink = ref('')
watch([() => route.query.task, () => route.query.notice, tasks], () => {
  const token = `${route.query.task ?? ''}:${route.query.notice ?? ''}`
  if (openedTaskLink.value === token) return
  const index = tasks.value.findIndex(t => t.id === route.query.task)
  if (index >= 0) { openedTaskLink.value = token; taskPage.value = Math.floor(index / taskSize.value) + 1; activeId.value = tasks.value[index]!.id; tab.value = 'Nhiệm vụ' }
}, { immediate: true })
useLiveRefresh(['tasks'], () => load(true), () => loading.value || busy.value)
</script>
<template>
  <main class="mobile-shell">
    <header class="shipper-topbar"><DistriFlowLogo dark/><NotificationBell/><span class="shipper-avatar">{{ auth.user?.username.slice(0,2).toUpperCase() }}</span></header>
    <div class="shipper-page-heading"><div><h1>{{ tab }}</h1></div><button class="shipper-refresh" :disabled="loading || busy" aria-label="Tải lại nhiệm vụ" @click="load"><RefreshCw :size="18"/></button></div>
    <p v-if="message" class="notice" role="status">{{ message }}</p>
    <p v-if="loading">Đang tải dữ liệu…</p>
    <section v-else-if="tab === 'Tài khoản'" class="task">
      <h2>{{ auth.user?.username }}</h2><p>{{ auth.user?.role }}</p><button @click="leave">Đăng xuất</button>
    </section>
    <section v-else-if="loadFailed" class="task"><h2>Chưa tải được nhiệm vụ</h2><p>Hãy tải lại trước khi tiếp tục xử lý.</p></section>
    <section v-else-if="tab === 'Lịch sử'" class="task">
      <p v-if="!history.length">Chưa có đơn giao nhận hoàn thành.</p>
      <p v-for="task in historyRows" :key="task.id">{{ task.code }} · <StatusBadge :status="task.status" /></p>
      <PaginationBar v-model:page="historyPage" v-model:page-size="historySize" :total="history.length" label="lịch sử nhiệm vụ"/>
    </section>
    <template v-else>
      <label v-if="tasks.length" for="task">Nhiệm vụ được phân công</label>
      <select v-if="tasks.length" id="task" v-model="activeId" :disabled="busy">
        <option v-for="task in taskRows" :key="task.id" :value="task.id">{{ task.code }}</option>
      </select>
      <PaginationBar v-if="tasks.length > 10" v-model:page="taskPage" v-model:page-size="taskSize" :total="tasks.length" label="nhiệm vụ" :disabled="busy || loading"/>
      <section v-if="active" class="task">
        <div class="row"><div><small>{{ active.code }}</small><h2>{{ active.warehouseName }}</h2></div><StatusBadge :status="active.status" /></div>
        <p>{{ active.packages.length }} kiện cần đối chiếu tại kho.</p>
        <div class="progress">Đã quét {{ active.scannedCodes.length }}/{{ active.packages.length }} kiện</div>
        <button v-if="can('tasks.respond') && !active.shipperAccepted" :disabled="busy" @click="command('respond', { accepted: true })">Nhận nhiệm vụ</button>
        <button v-else-if="can('tasks.arrive') && !active.arrivedAtWarehouse" :disabled="busy" @click="command('arrive')">Tôi đã đến kho</button>
        <template v-else-if="active.status === 'ready_for_handover'">
          <button v-if="tab !== 'Quét mã' && can('packages.scan')" class="outline" :disabled="busy" @click="tab = 'Quét mã'">Mở quét QR</button>
          <QrCamera v-if="tab === 'Quét mã' && can('packages.scan')" :key="`${active.id}:${active.version}`" :disabled="busy || loadFailed || scanUncertain || allScanned || !canScanTask(active)" @detected="submitScan"/>
          <p v-if="scanUncertain" class="scan-sync-warning" role="alert">Chưa xác minh kết quả hoặc phiên đã đổi. <button type="button" :disabled="loading || busy" @click="load">Tải lại nhiệm vụ</button> trước khi quét tiếp.</p>
          <form v-if="can('packages.scan')" @submit.prevent="submitScan(scanCode)">
            <label for="scan">Mã kiện</label><input id="scan" v-model="scanCode" required maxlength="80" autocomplete="off" autocapitalize="off" :spellcheck="false" :disabled="busy || scanUncertain || allScanned" placeholder="Nhập mã trên kiện" />
            <button :disabled="busy || scanUncertain || allScanned || !scanCode.trim()">{{ busy ? 'Đang đối chiếu…' : 'Đối chiếu kiện' }}</button>
          </form>
          <ul v-if="tab === 'Quét mã'" class="scan-package-list" aria-label="Danh sách đối chiếu kiện"><li v-for="code in active.packages" :key="code" :class="{ scanned: active.scannedCodes.includes(code) }"><span>{{ code }}</span><b>{{ active.scannedCodes.includes(code) ? 'Đã đối chiếu' : 'Chưa đối chiếu' }}</b></li></ul>
          <button v-if="can('handover.receive')" class="outline" :disabled="busy || scanUncertain || !allScanned" @click="command('shipper-confirm')">Xác nhận nhận hàng</button>
          <small v-if="!allScanned">Cần đối chiếu đủ kiện trước khi xác nhận.</small>
        </template>
        <template v-else-if="active.outboundId && ['handed_over','destination_arrived','delivered','completed'].includes(active.status)"><p>Đại lý nhận: <b>{{ active.destinationName }}</b></p><DeliveryProgress :delivery="active.delivery" :status="active.status"/><button v-if="active.status === 'handed_over' && can('delivery.update')" :disabled="busy" @click="command('destination-arrive')">Tôi đã đến đại lý</button><button v-if="active.status === 'destination_arrived' && can('delivery.update')" :disabled="busy" @click="command('delivery-confirm')">Xác nhận đã giao hàng</button><p v-if="active.status === 'delivered'">Đã giao hàng. Đang chờ đại lý xác nhận nhận hàng.</p><p v-if="active.status === 'completed'">Đại lý đã xác nhận nhận hàng. Đơn hoàn thành.</p></template><p v-else>{{ active.status === 'handed_over' ? 'Kho và shipper đã hoàn tất bàn giao.' : 'Đang chờ kho xác nhận. Tải lại để cập nhật.' }}</p>
      </section>
      <section v-else class="empty">Chưa có nhiệm vụ được phân công.</section>
    </template>
    <nav aria-label="Shipper"><button v-for="(item,index) in tabs" :key="item" :disabled="busy" :aria-current="tab === item ? 'page' : undefined" @click="tab = item"><component :is="tabIcons[index]" :size="19"/>{{ item }}</button></nav>
  </main>
</template>

<style scoped>
.scan-package-list{list-style:none;margin:18px 0;padding:0;border-top:1px solid #e2e8f0}.scan-package-list li{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid #e2e8f0;font-size:13px}.scan-package-list span{overflow-wrap:anywhere;min-width:0}.scan-package-list b{flex-shrink:0;color:#64748b;font-size:11px}.scan-package-list .scanned b{color:#047857}.scan-sync-warning{padding:12px;border:1px solid #fcd34d;border-radius:8px;background:#fffbeb;color:#92400e;font-size:13px;line-height:1.6}.scan-sync-warning button{display:inline;background:none;padding:0;color:#1d4ed8;min-height:32px;width:auto;margin:0;font:inherit;text-decoration:underline}
</style>
