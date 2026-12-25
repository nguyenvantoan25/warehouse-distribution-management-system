<script setup lang="ts">
import { computed, ref } from 'vue'
import { Truck, CheckCircle2, RefreshCw, AlertCircle } from 'lucide-vue-next'
import BaseDialog from '../../shared/components/BaseDialog.vue'
import { ApiError } from '../../shared/api/client'
import { can } from '../../app/access'
import type { Task } from '../../shared/types/domain'
import { assignTask, getDispatchTask, type Shipper } from './api'

const props = defineProps<{ tasks: Task[]; shippers: Shipper[] }>()
const emit = defineEmits<{ close: [uncertain: boolean]; updated: [task: Task, assigned: boolean]; complete: [count: number] }>()
const shipperId = ref(''); const lockedShipper = ref(''); const busy = ref(false)
const rows = ref(props.tasks.map(task => ({ task: { ...task }, state: 'pending' as 'pending'|'success'|'error'|'uncertain', message: '', retryable: true })))
const success = computed(() => rows.value.filter(row => row.state === 'success').length)
const pending = computed(() => rows.value.filter(row => row.state !== 'success' && row.retryable))
const totalPackages = computed(() => props.tasks.reduce((sum, task) => sum + task.packages.length, 0))
function close() { if (!busy.value) emit('close', rows.value.some(row => row.state === 'uncertain')) }
async function assign() {
  if (busy.value || !shipperId.value || !pending.value.length || !can('dispatch.assign')) return
  lockedShipper.value ||= shipperId.value
  busy.value = true
  // Each version/body stays frozen for safe retries after a lost response.
  try {
    for (const row of [...pending.value]) {
      try {
        const result = await assignTask(row.task, lockedShipper.value)
        row.state = 'success'; row.message = 'Đã phân bổ'; row.retryable = false; emit('updated', result, true)
      } catch (e) {
        const uncertain = !(e instanceof ApiError) || e.status >= 500
        row.state = uncertain ? 'uncertain' : 'error'
        row.retryable = uncertain
        row.message = uncertain ? 'Chưa xác định kết quả. Đọc lại trạng thái hoặc thử lại cùng lệnh.' : e instanceof Error ? e.message : 'Không phân bổ được phiếu'
      }
    }
  } finally { busy.value = false }
  if (success.value === rows.value.length) emit('complete', success.value)
}
async function verify() {
  if (busy.value) return
  busy.value = true
  try {
    for (const row of rows.value.filter(row => row.state !== 'success')) {
      try {
        const result = await getDispatchTask(row.task.id)
        const assigned = result.shipperId === lockedShipper.value && result.version > row.task.version
        emit('updated', result, assigned)
        if (assigned) {
          row.state = 'success'; row.message = 'Đã xác minh phân bổ trên máy chủ'; row.retryable = false
        } else if (result.version !== row.task.version) {
          row.state = 'error'; row.retryable = false; row.message = 'Phiếu đã thay đổi. Đóng cửa sổ và kiểm tra lại trước khi phân bổ.'
        }
      } catch (e) { row.message = e instanceof Error ? e.message : 'Chưa đọc được trạng thái mới' }
    }
  } finally { busy.value = false }
  if (success.value === rows.value.length) emit('complete', success.value)
}
</script>

<template>
  <BaseDialog title="Phân bổ shipper" :busy="busy" @close="close">
    <form class="assignment-form" @submit.prevent="assign">
      <div class="assignment-summary"><span><b>{{ tasks.length }}</b> phiếu</span><span><b>{{ totalPackages.toLocaleString('vi-VN') }}</b> kiện</span><Truck :size="25"/></div>
      <label class="assignment-label" for="assignment-shipper">Shipper nhận hàng <span>*</span></label>
      <select id="assignment-shipper" v-model="shipperId" required :disabled="busy || !!lockedShipper"><option value="">Chọn shipper</option><option v-for="shipper in shippers" :key="shipper.id" :value="shipper.id">{{ shipper.name }}</option></select>
      <p v-if="!shippers.length" class="assignment-warning" role="alert">Chưa có shipper hoạt động. Đóng cửa sổ và làm mới danh sách sau khi thêm tài khoản.</p>
      <div v-if="lockedShipper" class="assignment-progress" role="status">Đã ghi nhận {{ success }} / {{ tasks.length }} phiếu{{ busy ? ' · Đang xử lý…' : '' }}</div>
      <div class="assignment-list" aria-label="Phiếu được phân bổ">
        <div v-for="row in rows" :key="row.task.id" class="assignment-row" :class="`result-${row.state}`">
          <div><b>{{ row.task.code }}</b><span>{{ row.task.packages.length }} kiện <template v-if="row.task.shipperId">· Đang gán: {{ row.task.shipperName }}</template></span></div>
          <CheckCircle2 v-if="row.state === 'success'" :size="17"/><AlertCircle v-else-if="row.state !== 'pending'" :size="17"/>
          <p v-if="row.message" :role="row.state === 'success' ? undefined : 'alert'">{{ row.message }}</p>
        </div>
      </div>
      <p class="assignment-note">Chỉ đổi khi shipper chưa nhận nhiệm vụ. Mỗi phiếu được lưu riêng.</p>
      <div class="assignment-actions">
        <button v-if="lockedShipper && success < tasks.length" type="button" class="ops-button secondary" :disabled="busy" @click="verify"><RefreshCw :size="16"/> Đọc lại trạng thái</button>
        <button type="submit" class="ops-button" :disabled="busy || !shipperId || !pending.length || !can('dispatch.assign')" :title="!shipperId ? 'Chọn shipper để tiếp tục' : !pending.length ? 'Kiểm tra lại các phiếu lỗi trước khi phân bổ' : ''"><Truck :size="17"/>{{ busy ? 'Đang phân bổ…' : lockedShipper ? 'Thử lại phiếu chưa rõ kết quả' : 'Xác nhận phân bổ' }}</button>
      </div>
    </form>
  </BaseDialog>
</template>

<style scoped>
.assignment-form{display:grid;gap:16px;min-width:0}.assignment-summary{display:flex;align-items:center;gap:22px;padding:16px;background:#edf7f7;border:1px solid #d7e9e8;border-radius:10px;color:#476172;font-size:13px}.assignment-summary b{font-size:23px;color:#087f8c;margin-right:5px}.assignment-summary>svg{margin-left:auto;color:#087f8c}.assignment-label{margin:0;font-size:13px;font-weight:600}.assignment-label span{color:#b42318}.assignment-form select{width:100%;min-height:46px;padding:10px 12px;border:1px solid #dbe3ed;border-radius:9px;background:#fff;font:inherit;font-size:14px;margin:0}.assignment-list{max-height:240px;overflow:auto;border:1px solid #e2e8f0;border-radius:10px}.assignment-row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px 14px;border-bottom:1px solid #edf1f5}.assignment-row:last-child{border-bottom:0}.assignment-row>div{flex:1;min-width:0;display:grid;gap:5px}.assignment-row b{font-size:13px;overflow-wrap:anywhere}.assignment-row span{font-size:12px;color:#64748b}.assignment-row p{flex-basis:100%;font-size:12px;line-height:1.6;margin:0}.result-success{color:#047857;background:#f0faf5}.result-error,.result-uncertain{color:#a25a06;background:#fff9ed}.assignment-progress{font-size:13px;color:#087f8c}.assignment-note{font-size:12px;color:#64748b;line-height:1.6;margin:0}.assignment-warning{font-size:13px;color:#a25a06}.assignment-actions{position:sticky;bottom:-24px;display:flex;justify-content:flex-end;gap:8px;flex-wrap:wrap;background:#fff;padding:16px 0;margin-bottom:-8px;border-top:1px solid #e2e8f0;z-index:1}.assignment-actions button{min-height:44px;font-size:12px}.assignment-form select:focus-visible{outline:3px solid #087f8c;outline-offset:2px}@media(max-width:600px){.assignment-actions{bottom:-16px}.assignment-actions button{width:100%;justify-content:center}.assignment-list{max-height:190px}}
</style>
