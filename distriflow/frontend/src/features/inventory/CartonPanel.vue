<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Printer, ScanLine, RefreshCw } from 'lucide-vue-next'
import { can } from '../../app/access'
import { ApiError } from '../../shared/api/client'
import type { StockDocument } from '../../shared/types/documents'
import QrCamera from '../shipper/QrCamera.vue'
import PackageQrLabels from '../handover/PackageQrLabels.vue'
import { getCartons, getCartonDocument, scanCarton, type CartonKind, type CartonPage } from './carton-api'

const props = defineProps<{ document: StockDocument; kind: CartonKind; readOnly?: boolean }>()
const emit = defineEmits<{ updated: [document: StockDocument]; busy: [value: boolean] }>()
const data = ref<CartonPage | null>(null), page = ref(1), loading = ref(false), busy = ref(false)
const code = ref(''), condition = ref('good'), error = ref(''), notice = ref(''), printing = ref(false)
const cameraOpen = ref(false)
const loadError = ref('')
const retry = ref<{ code: string; condition: string; version: number } | null>(null)
let generation = 0
const total = computed(() => props.document.lines.reduce((sum, line) => sum + line.quantity, 0))
const canScan = computed(() => !props.readOnly && props.document.status === 'approved' && can(props.kind === 'inbound' ? 'inbound.manage' : 'outbound.manage'))
const progressCaption = computed(() => props.document.status === 'stocked' ? 'Đã nhập kho' : props.document.status === 'received' ? 'Đã kiểm nhận · chờ xếp vị trí' : props.document.status === 'approved' ? (props.document.cartonProgress?.scanned === total.value && total.value > 0 ? 'Đã quét đủ · chờ kho kiểm nhận' : 'Quét từng kiện bằng ứng dụng mobile nhập kho') : 'Phiếu chưa ở bước quét nhập')
const states: Record<string, string> = { expected: 'Chưa quét nhập', received: 'Đạt · chờ xếp', quarantined: 'Cách ly', stocked: 'Trong kho', reserved: 'Giữ cho phiếu xuất', issued: 'Đã xuất' }
async function load() {
  const current = ++generation
  loading.value = true; loadError.value = ''
  try { const result = await getCartons(props.kind, props.document.id, page.value); if (current === generation) data.value = result }
  catch (e) { if (current === generation) { data.value = null; loadError.value = e instanceof Error ? e.message : 'Không tải được mã Thùng' } }
  finally { if (current === generation) loading.value = false }
}
watch([() => props.document.id, () => props.document.version, page], load, { immediate: true })
async function submit(value = code.value) {
  if (busy.value || !canScan.value) return
  const payload = retry.value ?? { code: value.trim(), condition: condition.value, version: props.document.version }
  if (!payload.code || !/^[A-Z0-9-]{1,80}$/.test(payload.code)) { error.value = 'Quét QR mã Thùng hợp lệ, không dùng mã SKU hoặc đường dẫn.'; return }
  generation++; busy.value = true; emit('busy', true); error.value = ''; notice.value = ''
  try {
    await scanCarton(props.kind, props.document.id, payload)
    const result = await getCartonDocument(props.kind, props.document.id)
    retry.value = null; code.value = ''; notice.value = `Đã ghi nhận ${payload.code}.`
    emit('updated', result)
    await load()
  } catch (e) {
    if (!(e instanceof ApiError) || e.status >= 500) retry.value = payload
    else retry.value = null
    error.value = e instanceof Error ? e.message : 'Chưa xác minh kết quả. Thử lại cùng mã.'
    if (e instanceof ApiError && e.status === 409) {
      try { emit('updated', await getCartonDocument(props.kind, props.document.id)) } catch { /* Keep the visible error; never count locally. */ }
    }
  } finally { busy.value = false; emit('busy', false) }
}
</script>

<template>
  <section class="carton-panel" aria-label="Quản lý từng Thùng">
    <div class="carton-heading"><div><h3><ScanLine :size="18"/> {{ kind === 'inbound' ? 'Tiến trình quét nhập kho' : 'Quét Thùng xuất kho' }}</h3><p>{{ document.cartonProgress?.scanned ?? 0 }} / {{ total }} Thùng đã quét · 1 mã = 1 Thùng</p></div><button type="button" class="ops-button secondary" :disabled="busy || loading" @click="load"><RefreshCw :size="14"/> Tải mã Thùng</button></div>
    <div v-if="readOnly && kind === 'inbound'" class="intake-progress" aria-label="Tiến trình quét nhập"><progress :value="document.cartonProgress?.scanned ?? 0" :max="Math.max(total, 1)" :aria-label="`${document.cartonProgress?.scanned ?? 0}/${total} kiện đã quét`"/><span>{{ progressCaption }}</span></div>
    <p v-if="error || loadError" role="alert" class="ops-alert error">{{ error || loadError }}</p><p v-if="notice" role="status" class="ops-alert">{{ notice }}</p>
    <template v-if="canScan">
      <p v-if="retry" class="ops-alert" role="alert">Chưa xác minh lần quét trước. Thử lại cùng mã trước khi quét tiếp.</p>
      <form class="carton-scan-form" @submit.prevent="submit()"><label>Mã Thùng<input v-model="code" aria-label="Mã Thùng" maxlength="80" autocomplete="off" :disabled="busy || !!retry" placeholder="Quét QR hoặc nhập mã TH-…"/></label><label v-if="kind === 'inbound'">Tình trạng<select v-model="condition" aria-label="Tình trạng Thùng" :disabled="busy || !!retry"><option value="good">Đạt</option><option value="quarantined">Cách ly</option></select></label><button type="submit" class="ops-button" :disabled="busy || (!code.trim() && !retry)">{{ busy ? 'Đang đối chiếu…' : retry ? 'Thử lại lần quét' : 'Ghi nhận Thùng' }}</button></form>
      <details class="carton-camera" @toggle="cameraOpen = ($event.target as HTMLDetailsElement).open"><summary>Quét QR bằng camera</summary><QrCamera v-if="cameraOpen" :key="`${document.id}:${document.version}`" :disabled="busy || printing || !!retry || (document.cartonProgress?.scanned ?? 0) >= total" @detected="submit"/></details>
    </template>
    <p v-else class="carton-note">{{ document.status === 'submitted' ? 'Tem đã cấp theo phiếu. Kho quét từng Thùng sau khi duyệt.' : 'Danh sách mã Thùng được lưu theo phiếu.' }}</p>
    <p v-if="loading" role="status">Đang tải mã Thùng…</p>
    <template v-if="data">
      <div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>Mã Thùng</th><th>SKU · Tên hàng</th><th>Trạng thái</th><th>Đối chiếu</th></tr></thead><tbody><tr v-for="item in data.items" :key="item.code"><td>{{ item.code }}</td><td>{{ item.skuCode }} · {{ item.skuName }}</td><td>{{ states[item.state] ?? item.state }}</td><td>{{ item.scanned ? 'Đã quét' : 'Chưa quét' }}</td></tr><tr v-if="!data.items.length"><td colspan="4">{{ kind === 'outbound' && document.status === 'submitted' ? 'Kho duyệt để cấp phát đúng các Thùng.' : 'Chưa có mã Thùng.' }}</td></tr></tbody></table></div>
      <div class="carton-footer"><span>Trang {{ page }} / {{ Math.max(1, Math.ceil(data.total / 100)) }} · {{ data.total }} mã</span><div><button class="ops-button secondary" :disabled="page <= 1 || busy || loading" @click="page--">Trước</button><button class="ops-button secondary" :disabled="page * 100 >= data.total || busy || loading" @click="page++">Sau</button><button v-if="kind === 'inbound'" class="ops-button secondary" :disabled="!data.items.length || busy || loading" @click="printing = true"><Printer :size="15"/> In tem trang này</button></div></div>
    </template>
    <PackageQrLabels v-if="printing && data" :task-code="document.code" :warehouse-name="document.warehouseName" :codes="data.items.map(item => item.code)" :descriptions="Object.fromEntries(data.items.map(item => [item.code, `${item.skuCode} · ${item.skuName}`]))" title="Tem QR từng Thùng" unit-label="Thùng" @close="printing = false"/>
  </section>
</template>

<style scoped>
.intake-progress{display:grid;gap:8px;padding:14px 0;color:#64748b;font-size:13px}.intake-progress progress{width:100%;height:12px;accent-color:#087f8c}
.carton-panel{margin:18px 0;border-top:1px solid #e2e8f0;padding-top:18px;min-width:0}.carton-heading,.carton-footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}.carton-heading h3{display:flex;align-items:center;gap:8px;font-size:16px;color:#172b3a;margin:0}.carton-heading p,.carton-note,.carton-footer>span{font-size:12px;color:#64748b}.carton-scan-form{display:flex;align-items:end;flex-wrap:wrap;gap:12px;margin:16px 0}.carton-scan-form label{flex:1;min-width:150px;font-size:13px}.carton-scan-form input,.carton-scan-form select{display:block;width:100%;margin-top:6px;min-height:42px;border:1px solid #dce4eb;border-radius:7px;padding:8px;color:#172b3a;background:#fff}.carton-camera{margin:14px 0}.carton-camera summary{cursor:pointer;color:#087f8c;font-size:13px}.carton-panel .ops-table-wrap{max-height:320px;overflow:auto}.carton-panel th{position:sticky;top:0;z-index:1;background:#f6f8fa}.carton-footer{margin-top:12px}.carton-footer>div{display:flex;flex-wrap:wrap;gap:8px}.carton-panel :is(button,input,select,summary):focus-visible{outline:3px solid #087f8c;outline-offset:2px}@media(max-width:600px){.carton-scan-form{display:grid;grid-template-columns:1fr}.carton-scan-form label{min-width:0}}
</style>
