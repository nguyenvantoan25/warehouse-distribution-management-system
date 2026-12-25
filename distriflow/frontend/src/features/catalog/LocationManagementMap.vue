<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { Check, LockKeyhole, UnlockKeyhole, RefreshCw, MoveHorizontal, MoveVertical, MapPin, ZoomIn, ZoomOut } from 'lucide-vue-next'
import BaseDialog from '../../shared/components/BaseDialog.vue'
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'
import { confirmAction } from '../../shared/feedback/confirm'
import { initializeRacks } from '../inventory/rack-api'
import { getLocationConfiguration, setLocationAvailability, type LocationConfiguration, type ManagedLocation } from './location-management-api'

const data = ref<LocationConfiguration | null>(null)
const loading = ref(true); const busy = ref(false); const error = ref(''); const formError = ref(''); const notice = ref('')
const level = ref(1); const segment = ref(0); const preferredColumns = ref(0)
const rackWidth = ref(240)
const showPreview = ref(true)
const floorViewport = ref<HTMLElement | null>(null)
const viewportWidth = ref(0)
const displayedRackWidth = computed(() => showPreview.value
  ? Math.max(220, Math.min(240, Math.floor((viewportWidth.value - 152) / 6))) + rackWidth.value - 240
  : rackWidth.value)
const columnsPerBand = computed(() => showPreview.value ? 6 : preferredColumns.value || Math.max(1, Math.min(
  data.value?.layout.rows ?? 20, 8, Math.floor((viewportWidth.value - 8) / (rackWidth.value + 24)),
)))
watch(floorViewport, (element, _, onCleanup) => {
  if (!element) return
  const observer = new ResizeObserver(([entry]) => { viewportWidth.value = entry!.contentRect.width })
  observer.observe(element)
  onCleanup(() => observer.disconnect())
})
const search = ref(''); const status = ref(''); const selectedId = ref(''); const reason = ref('')
const selected = computed(() => data.value?.locations.find(l => l.id === selectedId.value))
const slotMap = computed(() => new Map((data.value?.locations ?? []).filter(l => l.layoutVersion === 2)
  .map(l => [`${l.row}:${l.level}:${l.column}`, l])))
const currentLocations = computed(() => data.value?.locations.filter(l => l.layoutVersion === 2) ?? [])
const configuredRows = computed(() => [...new Set(currentLocations.value.map(l => l.row).filter((r): r is number => r !== null))])
const segments = computed(() => Array.from({ length: Math.ceil((data.value?.layout.columns ?? 100) / 10) }, (_, i) => i))
const shownColumns = computed(() => Array.from({ length: showPreview.value ? 100 : 10 }, (_, i) => (showPreview.value ? 0 : segment.value * 10) + i + 1))
const matches = (l?: ManagedLocation) => !!l && (!status.value || (status.value === 'blocked' ? l.isBlocked : !l.isBlocked)) && l.code.toLocaleLowerCase('vi').includes(search.value.trim().toLocaleLowerCase('vi'))
const results = computed(() => search.value.trim() ? (data.value?.locations ?? []).filter(matches) : [])
const bands = computed(() => {
  const rows = Array.from({ length: showPreview.value ? 100 : data.value?.layout.rows ?? 20 }, (_, i) => i + 1)
  return Array.from({ length: Math.ceil(rows.length / columnsPerBand.value) }, (_, i) => rows.slice(i * columnsPerBand.value, (i + 1) * columnsPerBand.value))
})
const slot = (row: number, column: number) => slotMap.value.get(`${row}:${level.value}:${column}`)
function open(location: ManagedLocation) { selectedId.value = location.id; reason.value = ''; formError.value = ''; notice.value = '' }
function close() { if (!busy.value) selectedId.value = '' }
function jump(location: ManagedLocation) {
  if (location.layoutVersion === 2 && location.level && location.column) {
    level.value = location.level; segment.value = Math.floor((location.column - 1) / 10)
  }
  open(location)
}
async function load(silent: unknown = false) {
  if (silent !== true) loading.value = true
  error.value = ''
  try { data.value = await getLocationConfiguration() }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không tải được vị trí' }
  finally { loading.value = false }
}
async function initialize() {
  if (!data.value || busy.value || !await confirmAction('Khai báo 10.000 ô kệ đơn? Không thêm tồn hoặc ghi đè vị trí cũ.')) return
  busy.value = true
  try { await initializeRacks(data.value.warehouseId); await load(true) }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không khai báo được vị trí' }
  finally { busy.value = false }
}
async function save() {
  if (!selected.value || busy.value) return
  busy.value = true; formError.value = ''; notice.value = ''
  try {
    const result = await setLocationAvailability(selected.value, reason.value)
    data.value!.locations = data.value!.locations.map(l => l.id === result.id ? result : l)
    reason.value = ''
    notice.value = result.isBlocked ? 'Đã khóa vị trí. Hàng đang có không thay đổi.' : 'Đã mở vị trí.'
  } catch (e) { formError.value = e instanceof Error ? e.message : 'Chưa xác định kết quả, thử lại cùng nội dung hoặc tải lại vị trí.' }
  finally { busy.value = false }
}
async function reloadSelected() { await load(true); formError.value = error.value; reason.value = '' }
onMounted(load)
useLiveRefresh(['catalog'], () => load(true), () => loading.value || busy.value || !!selectedId.value)
</script>

<template>
  <section class="location-manager" aria-label="Quản lý trạng thái vị trí">
    <div class="ops-panel location-controls">
      <label>Tìm mã vị trí<input v-model="search" aria-label="Tìm mã vị trí" type="search" placeholder="Ví dụ K01-T01-C001"/></label>
      <label>Trạng thái vị trí<select v-model="status" aria-label="Trạng thái vị trí"><option value="">Tất cả</option><option value="using">Đang dùng</option><option value="blocked">Khóa</option></select></label>
      <label v-if="!showPreview">Bố cục kệ<select v-model.number="preferredColumns" aria-label="Bố cục kệ"><option :value="0">Tự vừa màn hình</option><option v-for="n in [2,3,4,5,6,8]" :key="n" :value="n">{{ n }} kệ / hàng</option></select></label>
      <button type="button" class="ops-icon-button" aria-label="Tải lại vị trí" title="Tải lại vị trí" :disabled="loading || busy" @click="load"><RefreshCw :size="19" aria-hidden="true"/></button>
    </div>
    <p v-if="error" class="ops-alert error" role="alert">{{ error }} <button class="ops-button secondary" @click="load">Thử lại</button></p>
    <p v-if="loading" role="status">Đang tải vị trí…</p>
    <template v-else-if="data && !error">
      <div class="location-levels" aria-label="Chọn tầng quản lý"><button v-for="n in data.layout.levels" :key="n" type="button" :aria-pressed="level === n" @click="level = n">Tầng {{ n }}</button></div>
      <div v-if="search.trim()" class="location-results" aria-label="Kết quả tìm mã vị trí"><button v-for="location in results.slice(0,8)" :key="location.id" type="button" @click="jump(location)">{{ location.code }}</button><span v-if="!results.length">Không tìm thấy vị trí.</span></div>
      <div v-if="!currentLocations.length" class="ops-panel location-empty"><p>Chưa khai báo ô trong sơ đồ.</p><button class="ops-button" :disabled="busy" @click="initialize">Khai báo vị trí kệ đơn</button></div>
      <template v-else>
        <div class="location-preview-switch" role="group" aria-label="Phạm vi sơ đồ">
          <button type="button" :aria-pressed="showPreview" @click="showPreview = true">Xem thử 100 kệ</button>
          <button type="button" :aria-pressed="!showPreview" @click="showPreview = false">Kệ đã khai báo</button>
        </div>
        <p v-if="showPreview" class="location-preview-note">100 kệ · 6 kệ mỗi hàng · Hiện đủ vị trí 1–100 của tầng đang chọn. Kệ màu xám chưa khai báo, không tạo thêm dữ liệu kho.</p>
        <div class="location-map-heading"><div v-if="!showPreview" class="location-segments" role="group" aria-label="Đoạn vị trí"><button v-for="part in segments" :key="part" type="button" :aria-pressed="segment === part" @click="segment = part">{{ part*10+1 }}–{{ (part+1)*10 }}</button></div><div class="location-key"><span><Check :size="14"/> Đang dùng</span><span><LockKeyhole :size="14"/> Khóa</span></div></div>
        <div class="location-view-tools">
          <span>{{ columnsPerBand }} kệ / hàng hiển thị</span>
          <div role="group" aria-label="Độ phóng sơ đồ">
            <button type="button" class="ops-icon-button" aria-label="Thu nhỏ kệ" title="Thu nhỏ kệ" :disabled="rackWidth <= 240" @click="rackWidth -= 40"><ZoomOut :size="18"/></button>
            <button type="button" class="location-fit" title="Tự vừa màn hình" @click="preferredColumns = 0; rackWidth = 240">Vừa màn hình</button>
            <button type="button" class="ops-icon-button" aria-label="Phóng to kệ" title="Phóng to kệ" :disabled="rackWidth >= 400" @click="rackWidth += 40"><ZoomIn :size="18"/></button>
          </div>
        </div>
        <div ref="floorViewport" class="location-floor-scroll" :class="{ 'location-all-positions': showPreview }" tabindex="0" role="region" aria-label="Sơ đồ các kệ đơn và lối đi">
          <div class="location-floor" :style="{ minWidth: `${columnsPerBand * displayedRackWidth + (columnsPerBand - 1) * 24 + 32}px` }">
            <template v-for="(band, bandIndex) in bands" :key="bandIndex">
              <div class="location-band" :style="{ gridTemplateColumns: Array.from({length: columnsPerBand},()=> `${displayedRackWidth}px`).join(' 24px '), justifyContent: 'center' }">
                <template v-for="(row, index) in band" :key="row">
                  <article class="location-rack" :class="{ unconfigured: !configuredRows.includes(row) }" :aria-label="`Kệ đơn K${row}`">
                    <header><b>K{{ row }}</b><span>{{ configuredRows.includes(row) ? `Tầng ${level}` : 'Chưa khai báo' }}</span></header>
                    <div class="location-rack-beam">
                      <template v-for="column in shownColumns" :key="column">
                        <button v-if="slot(row,column)" type="button" class="location-cell" :class="{ blocked: slot(row,column)!.isBlocked, dimmed: !matches(slot(row,column)) }" :aria-label="`${slot(row,column)!.code}: ${slot(row,column)!.isBlocked ? 'Khóa' : 'Đang dùng'}`" :title="`${slot(row,column)!.code} · ${slot(row,column)!.isBlocked ? 'Khóa' : 'Đang dùng'}`" @click="open(slot(row,column)!)"><span>{{ column }}</span><component v-if="!showPreview || slot(row,column)!.isBlocked" :is="slot(row,column)!.isBlocked ? LockKeyhole : Check" :size="12" aria-hidden="true"/></button>
                        <span v-else class="location-cell missing" :title="`Vị trí ${column} chưa được khai báo`"><span>{{ column }}</span></span>
                      </template>
                    </div>
                  </article>
                  <div v-if="index < band.length - 1" class="location-aisle vertical" aria-hidden="true"><MoveVertical :size="14"/><span>Lối đi</span></div>
                </template>
              </div>
              <div v-if="bandIndex < bands.length - 1" class="location-aisle horizontal" aria-hidden="true"><span/><MoveHorizontal :size="15"/> LỐI ĐI <span/></div>
            </template>
          </div>
        </div>
      </template>
    </template>
    <BaseDialog v-if="selectedId" title="Trạng thái vị trí" :busy="busy" @close="close">
      <template v-if="selected">
        <div class="location-detail-heading"><MapPin :size="22"/><h3>{{ selected.code }}</h3><span :class="{ blocked: selected.isBlocked }">{{ selected.isBlocked ? 'Khóa' : 'Đang dùng' }}</span></div>
        <dl class="location-address"><div><dt>Kệ</dt><dd>{{ selected.row ?? '—' }}</dd></div><div><dt>Tầng</dt><dd>{{ selected.level ?? '—' }}</dd></div><div><dt>Cột</dt><dd>{{ selected.column ?? '—' }}</dd></div></dl>
        <p class="location-policy">Khóa ngăn xếp hàng mới vào ô; không thay đổi tồn hoặc chặn xuất hàng đã có.</p>
        <p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
        <div v-if="formError" class="ops-alert error" role="alert">{{ formError }} <button type="button" class="ops-button secondary" :disabled="busy" @click="reloadSelected">Tải lại vị trí</button></div>
        <form class="location-change" @submit.prevent="save"><label>Lý do thay đổi<textarea v-model="reason" required minlength="3" maxlength="300" :disabled="busy"/></label><button type="submit" class="ops-button" :disabled="busy"> <component :is="selected.isBlocked ? UnlockKeyhole : LockKeyhole" :size="17"/>{{ busy ? 'Đang lưu…' : selected.isBlocked ? 'Mở vị trí' : 'Khóa vị trí' }}</button></form>
      </template>
      <p v-else role="alert">Vị trí không còn trong dữ liệu hiện tại.</p>
    </BaseDialog>
  </section>
</template>

<style scoped>
.location-all-positions .location-cell{min-height:26px;gap:1px;padding:2px 0}.location-all-positions .location-cell.blocked{position:relative}.location-all-positions .location-cell.blocked svg{width:8px;height:8px;position:absolute;right:0;bottom:0}.location-rack.unconfigured{background:#f8fafc;border-style:dashed}.location-rack.unconfigured header b{color:#64748b}
.location-preview-switch{display:flex;gap:8px;flex-wrap:wrap}.location-preview-switch button{min-height:44px;padding:10px 16px;background:white;color:#64748b;border:1px solid #dbe3ed;font:inherit;font-size:13px}.location-preview-switch button[aria-pressed=true]{background:#087f8c;color:white;border-color:#087f8c}.location-preview-note{margin:0;color:#64748b;font-size:12px;line-height:1.6}
.location-view-tools{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;color:#64748b;font-size:12px}.location-view-tools>div{display:flex;align-items:center;gap:4px;background:white;border:1px solid #dbe3ed;border-radius:10px;padding:3px}.location-view-tools button{height:40px;min-width:40px;background:white;border:0;color:#263c4e}.location-view-tools button:disabled{opacity:.35;cursor:not-allowed}.location-fit{padding:0 12px;font:inherit;font-size:12px}
.location-manager{display:grid;gap:16px;min-width:0;color:#263c4e}.location-controls{display:flex;align-items:end;gap:16px;flex-wrap:wrap;padding:16px}.location-controls label{display:grid;gap:7px;margin:0;color:#64748b;font-size:13px;font-weight:500;flex:1;min-width:150px}.location-controls label:first-child{flex:2}.location-controls :is(input,select){height:42px;width:100%;margin:0;border:1px solid #dbe3ed;border-radius:8px;padding:8px 12px;font:inherit;background:white;color:#263c4e}.location-controls>.ops-icon-button{width:42px;min-height:42px;border:1px solid #dbe3ed}.location-levels{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}.location-levels button{min-height:44px;background:white;color:#64748b;border:1px solid #dbe3ed;font:inherit;font-size:14px}.location-levels button[aria-pressed=true]{background:#233e50;color:white;border-color:#233e50}.location-map-heading{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.location-segments{display:flex;gap:6px;flex-wrap:wrap}.location-segments button{background:white;color:#64748b;border:1px solid #dbe3ed;padding:8px;font:inherit;font-size:12px;min-height:36px}.location-segments button[aria-pressed=true]{background:#233e50;color:white;border-color:#233e50}.location-key{display:flex;gap:16px;font-size:12px}.location-key span{display:flex;align-items:center;gap:5px;color:#087f8c}.location-key span:last-child{color:#9a5c20}.location-floor-scroll{max-width:100%;max-height:760px;overflow:auto;border:1px solid #dbe3ed;border-radius:12px;overscroll-behavior:contain}.location-floor{padding:16px;background:#f3f7f9;background-image:radial-gradient(#d4dfe6 .7px,transparent .7px);background-size:16px 16px}.location-band{display:grid;align-items:center}.location-rack{padding:12px;background:#fff;border:1px solid #cbd8e2;border-radius:9px;min-width:0;box-shadow:0 3px 0 #d5e0e8}.location-rack header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:10px}.location-rack header b{font-size:15px;color:#274f64}.location-rack header span{font-size:11px;color:#8093a3}.location-rack-beam{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:3px;border-block:3px solid #94aebe;background:#e3eaf0;padding:5px 3px;border-radius:4px}.location-cell{display:grid;place-content:center;justify-items:center;gap:5px;min-width:0;min-height:42px;padding:3px 0;border:1px solid #aed9cb;border-radius:4px;background:#e5f5ef;color:#176c57;font:inherit;cursor:pointer}.location-cell span{font-size:10px;font-variant-numeric:tabular-nums}.location-cell.blocked{background:#fff0e3;color:#955018;border-color:#eac19d}.location-cell.dimmed{opacity:.22}.location-cell.missing{border:1px dashed #cbd5e1;background:#f8fafc;color:#94a3b8;cursor:default}.location-cell:hover{box-shadow:0 0 0 2px #087f8c}.location-aisle{display:flex;align-items:center;justify-content:center;color:#7d93a5;font-size:10px;letter-spacing:.12em}.location-aisle.vertical{flex-direction:column;gap:6px;height:100%;min-height:84px}.location-aisle.vertical span{writing-mode:vertical-rl}.location-aisle.horizontal{gap:12px;margin:12px 0;min-height:34px;border-block:1px dashed #c6d6e1}.location-aisle.horizontal>span{height:1px;background:#d8e2ea;flex:1}.location-results{display:flex;gap:8px;flex-wrap:wrap;font-size:13px}.location-results button{background:#eaf6f3;color:#087f8c;border:1px solid #c8e0d8;padding:7px 10px;min-height:36px;font:inherit;font-size:12px}.location-empty{padding:24px;display:grid;gap:16px;justify-items:start}.location-manager :is(button,input,select):focus-visible{outline:3px solid #087f8c;outline-offset:2px}.location-detail-heading{display:flex;align-items:center;gap:10px;flex-wrap:wrap;color:#087f8c}.location-detail-heading h3{margin:0;color:#263c4e;font-size:19px}.location-detail-heading>span{margin-left:auto;padding:6px 9px;background:#e5f5ef;color:#176c57;border-radius:6px;font-size:12px}.location-detail-heading>span.blocked{background:#fff0e3;color:#955018}.location-address{display:grid;grid-template-columns:repeat(3,1fr);margin:24px 0;padding:16px 0;border-block:1px solid #e2e8f0;text-align:center}.location-address dt{font-size:12px;color:#64748b}.location-address dd{margin:8px 0 0;font-size:20px;font-weight:600}.location-policy{font-size:13px;line-height:1.7;color:#64748b}.location-change{display:grid;gap:16px;margin-top:20px;justify-items:start}.location-change label{display:grid;gap:8px;width:100%;margin:0;font-size:13px;color:#64748b}.location-change textarea{min-height:80px;padding:10px;border:1px solid #dbe3ed;border-radius:8px;font:inherit;resize:vertical;width:100%}
@media(max-width:600px){.location-controls{gap:12px}.location-controls label:first-child{flex-basis:100%}.location-controls label{min-width:100px}.location-levels{gap:5px}.location-levels button{font-size:12px}.location-segments{gap:5px}.location-segments button{font-size:11px}.location-key{margin-top:4px}}
</style>
