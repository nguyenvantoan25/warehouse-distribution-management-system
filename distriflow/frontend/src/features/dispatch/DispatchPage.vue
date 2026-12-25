<script setup lang="ts">
import { computed, onMounted, ref, nextTick } from 'vue'
import { Truck, Search, RefreshCw, UserRoundPlus, X } from 'lucide-vue-next'
import { can } from '../../app/access'
import type { Task } from '../../shared/types/domain'
import PaginationBar from '../../shared/components/PaginationBar.vue'
import StatusBadge from '../../shared/components/StatusBadge.vue'
import { usePagination } from '../../shared/composables/usePagination'
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'
import { getDispatchTasks, getDispatchShippers, type Shipper } from './api'
import { canAssign, assignmentUnavailable } from './dispatch-rules'
import DispatchAssignmentDialog from './DispatchAssignmentDialog.vue'

const tasks = ref<Task[]>([]); const shippers = ref<Shipper[]>([])
const loading = ref(true); const loaded = ref(false); const error = ref(''); const notice = ref('')
const selected = ref<string[]>([]); const search = ref(''); const view = ref('eligible')
const dialogTasks = ref<Task[]>([])
const listElement = ref<HTMLElement | null>(null)
let returnTarget: HTMLElement | null = null
function restoreFocus() {
  nextTick(() => {
    if (returnTarget?.isConnected && !returnTarget.matches(':disabled')) returnTarget.focus()
    else listElement.value?.querySelector<HTMLButtonElement>('.dispatch-tabs button[aria-pressed=true]')?.focus()
  })
}
const eligible = computed(() => tasks.value.filter(canAssign))
const assigned = computed(() => tasks.value.filter(task => !!task.shipperId))
const filtered = computed(() => (view.value === 'eligible' ? eligible.value : assigned.value).filter(task => `${task.code} ${task.shipperName} ${task.destinationName ?? ''}`.toLocaleLowerCase('vi').includes(search.value.toLocaleLowerCase('vi'))))
const chosen = computed(() => eligible.value.filter(task => selected.value.includes(task.id)))
const { items: rows, page, pageSize } = usePagination(filtered, () => `${search.value}:${view.value}`)
const selectableRows = computed(() => rows.value.filter(canAssign))
const allSelected = computed(() => !!selectableRows.value.length && selectableRows.value.every(task => selected.value.includes(task.id)))
const selectionPackages = computed(() => chosen.value.reduce((sum, task) => sum + task.packages.length, 0))
function toggleAll() {
  const ids = new Set(selectableRows.value.map(task => task.id))
  selected.value = allSelected.value ? selected.value.filter(id => !ids.has(id)) : [...new Set([...selected.value, ...ids])]
}
async function load() {
  if (dialogTasks.value.length) return
  loading.value = true; error.value = ''
  try {
    const [nextTasks, nextShippers] = await Promise.all([getDispatchTasks(), getDispatchShippers()])
    tasks.value = nextTasks; shippers.value = nextShippers; loaded.value = true
    const available = new Set(nextTasks.filter(canAssign).map(task => task.id))
    const removed = selected.value.filter(id => !available.has(id)).length
    selected.value = selected.value.filter(id => available.has(id))
    if (removed) notice.value = `${removed} phiếu đã thay đổi và được bỏ khỏi lựa chọn. Vui lòng kiểm tra danh sách.`
  } catch (e) { error.value = e instanceof Error ? e.message : 'Không thể tải điều phối' }
  finally { loading.value = false }
}
function openDialog(selection: Task[]) {
  if (!selection.length || loading.value || error.value || !can('dispatch.assign')) return
  returnTarget = document.activeElement instanceof HTMLElement ? document.activeElement : null
  dialogTasks.value = selection.filter(canAssign).map(task => ({ ...task })); notice.value = ''
}
function updated(task: Task, assigned: boolean) {
  tasks.value = tasks.value.map(item => item.id === task.id ? task : item)
  if (assigned || !canAssign(task)) selected.value = selected.value.filter(id => id !== task.id)
}
function complete(count: number) { notice.value = `Đã ghi nhận ${count} phiếu phân bổ.`; dialogTasks.value = []; restoreFocus() }
function closeDialog(uncertain: boolean) {
  dialogTasks.value = []
  restoreFocus()
  if (uncertain) notice.value = 'Có phiếu chưa xác định kết quả. Làm mới và kiểm tra shipper trước khi phân bổ lại.'
}
onMounted(load)
useLiveRefresh(['tasks','shippers'], load, () => loading.value || !!dialogTasks.value.length)
</script>

<template>
  <div class="ops-page-heading"><div><h1>Phân bổ vận chuyển</h1></div><button class="ops-button secondary" :disabled="loading || !!dialogTasks.length" @click="load"><RefreshCw :size="16"/> Làm mới</button></div>
  <div class="dispatch-page">
    <p v-if="error" class="ops-alert error" role="alert">{{ error }} <span v-if="loaded">· Dữ liệu lần tải trước, chưa thể phân bổ.</span><button class="ops-button secondary" :disabled="loading" @click="load">Thử lại</button></p>
    <p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
    <p v-if="loading && !loaded" class="ops-loading" role="status">Đang tải danh sách phiếu…</p>
    <article v-if="loaded" ref="listElement" class="ops-panel dispatch-list">
      <header class="dispatch-toolbar"><div class="dispatch-tabs" role="group" aria-label="Danh sách điều phối"><button type="button" :aria-pressed="view === 'eligible'" @click="view = 'eligible'">Có thể phân bổ <b>{{ eligible.length }}</b></button><button type="button" :aria-pressed="view === 'assigned'" @click="view = 'assigned'">Đã phân công <b>{{ assigned.length }}</b></button></div><div class="ops-search"><Search :size="16"/><input v-model="search" placeholder="Mã phiếu, shipper, đại lý…" aria-label="Tìm phiếu phân bổ"/></div></header>
      <div class="dispatch-caption"><span>{{ filtered.length }} phiếu · Gán shipper ngay tại dòng hoặc chọn nhiều phiếu</span><button v-if="can('dispatch.assign')" type="button" class="ops-button" :disabled="!chosen.length || loading || !!error" :title="!chosen.length ? 'Chọn ít nhất một phiếu' : ''" @click="openDialog(chosen)"><UserRoundPlus :size="17"/> Phân bổ đã chọn</button></div>
      <div class="ops-table-wrap"><table class="ops-table dispatch-table"><thead><tr><th><input type="checkbox" :checked="allSelected" :disabled="loading || !!error || !selectableRows.length" aria-label="Chọn tất cả trên trang" @change="toggleAll"/></th><th>Mã phiếu</th><th>Đại lý nhận</th><th>Shipper</th><th class="numeric">Số kiện</th><th>Trạng thái</th><th class="align-center">Phân bổ</th></tr></thead><tbody>
        <tr v-for="task in rows" :key="task.id" :class="{ 'row-selected': selected.includes(task.id) }"><td><input v-model="selected" :value="task.id" type="checkbox" :disabled="loading || !!error || !canAssign(task)" :aria-label="`Chọn ${task.code}`" :title="assignmentUnavailable(task)"/></td><td><RouterLink class="ops-code" :to="`/admin/handovers/${task.id}`">{{ task.code }}</RouterLink></td><td>{{ task.destinationName || '—' }}</td><td>{{ task.shipperId ? task.shipperName : 'Chưa phân công' }}</td><td class="numeric">{{ task.packages.length }}</td><td><StatusBadge :status="task.status"/><small v-if="task.shipperAccepted" class="module-cell-note">Shipper đã nhận nhiệm vụ</small></td><td class="align-center"><button v-if="can('dispatch.assign')" type="button" class="ops-icon-button dispatch-row-action" :disabled="loading || !!error || !canAssign(task)" :aria-label="`${task.shipperId ? 'Đổi shipper' : 'Phân bổ'} ${task.code}`" :title="assignmentUnavailable(task) || (task.shipperId ? 'Đổi shipper' : 'Phân bổ shipper')" @click="openDialog([task])"><UserRoundPlus :size="19"/></button></td></tr>
        <tr v-if="!filtered.length"><td colspan="7" class="ops-empty">Không có phiếu phù hợp.</td></tr>
      </tbody></table></div>
      <PaginationBar v-model:page="page" v-model:page-size="pageSize" :total="filtered.length" label="phiếu phân bổ" :disabled="loading"/>
    </article>
    <div v-if="chosen.length" class="ops-selection-summary dispatch-selection" role="region" aria-label="Phiếu đang chọn"><span>Đã chọn <b>{{ chosen.length }}</b> phiếu · {{ selectionPackages }} kiện</span><div><button type="button" class="ops-icon-button" aria-label="Bỏ chọn tất cả" title="Bỏ chọn tất cả" @click="selected = []"><X :size="18"/></button><button class="ops-button" :disabled="loading || !!error" @click="openDialog(chosen)"><Truck :size="17"/> Phân bổ {{ chosen.length }} phiếu</button></div></div>
    <DispatchAssignmentDialog v-if="dialogTasks.length" :tasks="dialogTasks" :shippers="shippers" @updated="updated" @complete="complete" @close="closeDialog"/>
  </div>
</template>

<style scoped>
.dispatch-page{display:grid;gap:18px;min-width:0}.dispatch-list{overflow:hidden;min-width:0}.dispatch-toolbar{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;padding:20px}.dispatch-tabs{display:flex;gap:6px;flex-wrap:wrap}.dispatch-tabs button{display:flex;align-items:center;gap:9px;min-height:44px;background:#f1f5f9;color:#64748b;border:1px solid transparent;font:inherit;font-size:13px;padding:9px 13px;border-radius:9px}.dispatch-tabs button[aria-pressed=true]{background:#e7f4f4;color:#087f8c;border-color:#bcdfe0}.dispatch-tabs b{font-size:11px;padding:3px 7px;border-radius:5px;background:#fff}.dispatch-toolbar .ops-search{min-width:240px;max-width:360px;flex:1}.dispatch-caption{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:0 20px 18px;color:#64748b;font-size:12px}.dispatch-caption button{min-height:42px;flex-shrink:0;font-size:12px}.dispatch-table{min-width:850px}.dispatch-row-action{width:40px;min-height:40px;border:1px solid #dbe5ec;color:#087f8c}.dispatch-row-action:disabled{color:#94a3b8;opacity:.45;cursor:not-allowed}.dispatch-table input[type=checkbox]{width:17px;height:17px;accent-color:#087f8c}.dispatch-selection{position:sticky;bottom:16px;z-index:20;display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 20px;background:#fff;border:1px solid #b9dada;border-radius:12px;box-shadow:0 8px 32px #163b4b1f}.dispatch-selection>div{display:flex;align-items:center;gap:8px}.dispatch-selection .ops-button{font-size:12px;min-height:44px}.dispatch-selection .ops-icon-button{width:40px;min-height:40px;border:1px solid #e2e8f0}.dispatch-page button:focus-visible{outline:3px solid #087f8c;outline-offset:2px}@media(max-width:600px){.dispatch-toolbar{padding:16px;gap:14px}.dispatch-toolbar .ops-search{min-width:0;max-width:none;flex-basis:100%}.dispatch-tabs{width:100%}.dispatch-tabs button{flex:1;justify-content:center;font-size:12px;padding:8px}.dispatch-caption{padding:0 16px 16px;flex-direction:column;align-items:stretch}.dispatch-caption button{justify-content:center}.dispatch-selection{bottom:8px;padding:12px;flex-wrap:wrap;font-size:12px}.dispatch-selection>div{justify-content:flex-end;width:100%}.dispatch-selection .ops-button{flex:1;justify-content:center}}
</style>
