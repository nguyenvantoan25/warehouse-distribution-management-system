<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { computed, nextTick, onMounted, ref } from 'vue'
import RackFloorPlan from './RackFloorPlan.vue'
import { RefreshCw, Layers, Info, Map, PanelTop, Search, PackageOpen, ArrowUpRight, Box } from 'lucide-vue-next'
import { getRackMap, initializeRacks, type RackMap, type RackLocation } from './rack-api'
import { coordinateKey, levelPolicy, locationLoad, matchesRack, rackStatusLabels, suggestedCode } from './rack-map'

withDefaults(defineProps<{ showOverview?: boolean }>(), { showOverview: true })
const data = ref<RackMap | null>(null)
const loading = ref(false)
const saving = ref(false)
const error = useNotice('error')
const notice = useNotice()
const row = ref(1)
const level = ref(1)
const view = ref<'floor' | 'elevation'>('floor')
const search = ref('')
const status = ref('')
const selectedKey = ref('')
const updatedAt = ref('')
const segment = ref(0)
const segmentSize = 20
const startColumn = computed(() => segment.value * segmentSize + 1)
const visibleColumns = computed(() => Array.from({ length: Math.min(segmentSize, (data.value?.layout.columns ?? 0) - startColumn.value + 1) }, (_, i) => startColumn.value + i))
const segments = computed(() => Array.from({ length: Math.ceil((data.value?.layout.columns ?? 0) / segmentSize) }, (_, i) => ({ index: i, from: i * segmentSize + 1, to: Math.min((i + 1) * segmentSize, data.value!.layout.columns) })))

const locations = computed(() => new globalThis.Map((data.value?.locations ?? []).map(l => [coordinateKey(l.row, l.level, l.column), l])))
const levels = computed(() => Array.from({ length: data.value?.layout.levels ?? 0 }, (_, i) => (data.value?.layout.levels ?? 0) - i))
const configured = computed(() => data.value?.locations.length ?? 0)
const occupied = computed(() => data.value?.locations.filter(l => l.items.length).length ?? 0)
const selected = computed(() => locations.value.get(selectedKey.value))
const selectedLoad = computed(() => locationLoad(selected.value, selected.value?.level ?? level.value))
const currentPolicy = computed(() => levelPolicy(level.value))
function selectSlot(key: string) {
  selectedKey.value = key
  const [nextRow, nextLevel, nextColumn] = key.split(':').map(Number)
  if (nextRow && nextLevel) { row.value = nextRow; level.value = nextLevel; segment.value = Math.floor((nextColumn! - 1) / segmentSize) }
}
function openRow(number: number) {
  if (row.value !== number) selectedKey.value = ''
  row.value = number; view.value = 'elevation'
}
const rowSummaries = computed(() => Array.from({ length: data.value?.layout.rows ?? 0 }, (_, i) => {
  const number = i + 1
  const cells = data.value?.locations.filter(l => l.row === number) ?? []
  return { number, configured: cells.length, occupied: cells.filter(l => l.items.length).length }
}))
const cells = computed(() => levels.value.map(level => ({ level, slots: visibleColumns.value.map(column => {
    const key = coordinateKey(row.value, level, column)
    const location = locations.value.get(key)
    return { key, column, location, code: location?.code ?? suggestedCode(row.value, level, column),
      matches: matchesRack(location, search.value, status.value) }
  })
})))
const matchCount = computed(() => cells.value.reduce((n, level) => n + level.slots.filter(s => s.matches).length, 0))
const levelSummaries = computed(() => Array.from({ length: data.value?.layout.levels ?? 0 }, (_, i) => {
  const number = i + 1
  const list = data.value?.locations.filter(l => l.level === number) ?? []
  return { number, occupied: list.filter(l => l.items.length).length }
}))
const statusCounts = computed(() => {
  const counts = { unconfigured: (data.value?.layout.totalPositions ?? 0) - configured.value, empty: 0, occupied: 0, reserved: 0, unavailable: 0 }
  for (const location of data.value?.locations ?? []) counts[location.status]++
  return counts
})
const filteredLocations = computed(() => (data.value?.locations ?? []).filter(l => matchesRack(l, search.value, status.value)))
const visibleMatches = computed(() => view.value === 'elevation' ? matchCount.value : Array.from({ length: data.value?.layout.rows ?? 0 }, (_, r) =>
  visibleColumns.value.map(column => matchesRack(locations.value.get(coordinateKey(r + 1, level.value, column)), search.value, status.value))
).flat().filter(Boolean).length)
function jumpTo(location: RackLocation) {
  level.value = location.level; row.value = location.row
  selectSlot(coordinateKey(location.row, location.level, location.column))
  nextTick(() => document.querySelector('.rack-map .rack-slot.chosen')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }))
}
function statusLabel(location?: RackLocation) { return rackStatusLabels[location?.status ?? 'unconfigured'] }
async function load(silent: unknown = false) {
  silent = silent === true;
  if (!silent) loading.value = true; error.value = ''
  try { data.value = await getRackMap(); updatedAt.value = new Date().toLocaleTimeString('vi-VN') }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không tải được bản đồ kệ' }
  finally { loading.value = false }
}
async function initialize() {
  if (!data.value?.warehouse || saving.value) return
  if (!await confirmAction('Khai báo đủ 10.000 vị trí kệ đơn (20 kệ × 5 tầng × 100 ô) trong kho này? Không tạo hàng tồn và không ghi đè vị trí cũ.')) return
  saving.value = true; error.value = ''; notice.value = ''
  try {
    const result = await initializeRacks(data.value.warehouse.id)
    notice.value = `Đã khai báo ${result.created} vị trí mới. Tổng ${result.configured} vị trí kệ đơn; không thêm hàng tồn.`
    await load()
  } catch (e) { error.value = e instanceof Error ? e.message : 'Không khai báo được vị trí' }
  finally { saving.value = false }
}
onMounted(load)
import { useNotice } from '../../shared/feedback/notifications'
import { confirmAction } from '../../shared/feedback/confirm'
useLiveRefresh(['inventory', 'catalog'], () => load(true), () => loading.value || saving.value)
</script>

<template>
  <section class="rack-map" aria-label="Bản đồ vị trí kệ đơn">
    <div v-if="showOverview" class="ops-panel rack-intro">
      <div class="rack-heading">
        <div><h2><Layers :size="20"/> Bản đồ kho 2D</h2><p>{{ data?.warehouse?.name ?? 'Kho trong phạm vi tài khoản' }} · 10.000 vị trí kệ đơn</p></div>
        <button class="ops-button secondary" :disabled="loading || saving" @click="load"><RefreshCw :size="15"/> Tải lại bản đồ</button>
      </div>
      <p class="rack-disclaimer"><Info :size="15"/> 20 kệ × 5 tầng × 100 ô · 1 Thùng/ô · Bố cục minh họa, không theo tỷ lệ thực tế.</p>
    </div>
    <p v-if="error" class="ops-alert" role="alert">{{ error }}<span v-if="data"> · Đang hiển thị dữ liệu từ lần tải thành công gần nhất, có thể chưa cập nhật.</span></p>
    <p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
    <p v-if="loading" class="ops-loading">Đang tải vị trí…</p>
    <template v-else-if="data">
      <div v-if="configured < data.layout.totalPositions" class="ops-panel rack-setup">
        <div><h3>{{ configured }} / {{ data.layout.totalPositions }} vị trí đã khai báo</h3><p>Ô nét đứt: vị trí chưa khai báo.</p></div>
        <button v-if="data.warehouse" class="ops-button" :disabled="saving" @click="initialize">{{ saving ? 'Đang khai báo…' : 'Khai báo đủ 10.000 vị trí' }}</button>
        <p v-else role="alert">Chưa có kho tổng khả dụng. Vui lòng kiểm tra cấu hình hệ thống.</p>
      </div>
      <div v-if="showOverview" class="rack-summary" aria-label="Thống kê vị trí">
        <div><span><Layers :size="15"/> Tổng vị trí đã tạo</span><b>{{ configured }} <small>/ {{ data.layout.totalPositions }}</small></b></div>
        <div><span><Box :size="15"/> Vị trí có hàng</span><b>{{ occupied }}</b></div>
        <div><span><PackageOpen :size="15"/> Chưa ghi nhận hàng</span><b>{{ configured - occupied }}</b></div>
        <div><span><PanelTop :size="15"/> Chưa khai báo</span><b>{{ data.layout.totalPositions - configured }}</b></div>
      </div>
      <p v-if="showOverview && (data.otherLocationCount || data.unmappedBalanceCount)" class="ops-alert" role="note">
        Có {{ data.otherLocationCount }} vị trí khác ngoài sơ đồ và {{ data.unmappedBalanceCount }} dòng tồn dương chưa nằm trên sơ đồ này. Chưa tự gán vị trí.
      </p>
      <div class="rack-controls ops-panel">
        <div class="rack-view-switch" aria-label="Chế độ bản đồ">
          <button type="button" :aria-pressed="view === 'floor'" @click="view = 'floor'"><Map :size="17"/> Mặt bằng 2D</button>
          <button type="button" :aria-pressed="view === 'elevation'" @click="view = 'elevation'"><PanelTop :size="17"/> Mặt đứng hàng</button>
        </div>
        <span v-if="showOverview" class="rack-live"><i/> {{ error ? 'Chưa đồng bộ được dữ liệu mới' : 'Tự cập nhật theo biến động tồn kho' }}</span>
        <button v-else class="ops-icon-button" type="button" aria-label="Tải lại bản đồ" title="Tải lại bản đồ" :disabled="loading || saving" @click="load"><RefreshCw :size="18" aria-hidden="true"/></button>
      </div>
      <div v-if="view === 'floor'" class="rack-floor-levels" aria-label="Chọn tầng kho">
        <button v-for="item in levelSummaries" :key="item.number" type="button" :aria-pressed="level === item.number" @click="level = item.number; selectedKey = ''">
          <span>Tầng {{ String(item.number).padStart(2, '0') }}</span><small v-if="showOverview">{{ item.occupied }} / {{ data.layout.rows * data.layout.columns }} có hàng</small><i v-if="showOverview" class="rack-level-meter" aria-hidden="true"><i :style="{ width: `${item.occupied / (data.layout.rows * data.layout.columns) * 100}%` }"/></i>
        </button>
      </div>
      <div v-if="view === 'elevation'" class="rack-rows" aria-label="Chọn hàng kệ">
        <button v-for="summary in rowSummaries" :key="summary.number" type="button" :aria-pressed="row === summary.number" @click="row = summary.number; selectedKey = ''">
          <b>Hàng {{ String(summary.number).padStart(2, '0') }}</b><span v-if="showOverview">{{ summary.occupied }} có hàng</span><small v-if="showOverview">{{ summary.configured }} / 500 khai báo</small>
        </button>
      </div>
      <div class="rack-workspace">
        <section class="ops-panel rack-elevation">
          <div class="rack-toolbar">
            <h3 v-if="view === 'elevation'">Hàng {{ String(row).padStart(2, '0') }} · Mặt đứng quy ước</h3>
            <h3 v-else>Tầng {{ String(level).padStart(2, '0') }} <span class="rack-title-note">/ Mặt bằng 20 kệ</span></h3>
            <label class="rack-filter">Tìm mã vị trí / SKU / chủ hàng<input v-model="search" type="search" placeholder="Ví dụ K01-T01-C001 hoặc mã SKU"/></label>
            <label class="rack-filter">Lọc trạng thái<select v-model="status" aria-label="Lọc trạng thái"><option value="">Tất cả vị trí</option><option v-for="(label, key) in rackStatusLabels" :key="key" :value="key">{{ label }}</option></select></label>
          </div>
          <div v-if="search.trim()" class="rack-search-results" aria-live="polite">
            <Search :size="15"/><span>{{ filteredLocations.length }} vị trí đã khai báo phù hợp trong toàn kho.</span>
            <button v-if="filteredLocations.length" type="button" @click="jumpTo(filteredLocations[0]!)">Đến kết quả đầu tiên</button>
          </div>
          <div v-if="search.trim() && filteredLocations.length" class="rack-result-list" aria-label="Kết quả tìm vị trí">
            <button v-for="location in filteredLocations.slice(0, 8)" :key="location.id" type="button" @click="jumpTo(location)">{{ location.code }}</button>
            <small v-if="filteredLocations.length > 8">Hiển thị 8 kết quả đầu</small>
          </div>
          <div class="rack-canvas-meta"><span>{{ visibleMatches }} / {{ view === 'floor' ? data.layout.rows * visibleColumns.length : data.layout.levels * visibleColumns.length }} ô phù hợp</span><span v-if="view === 'floor'">Cấp {{ currentPolicy.grade }} · {{ currentPolicy.capacity }} Thùng/vị trí</span></div>
          <div class="rack-segments" role="group" aria-label="Đoạn cột đang xem"><span>Đoạn kệ</span><button v-for="part in segments" :key="part.index" type="button" :aria-pressed="segment === part.index" @click="segment = part.index">{{ String(part.from).padStart(3, '0') }}–{{ String(part.to).padStart(3, '0') }}</button></div>
          <RackFloorPlan v-if="view === 'floor'" :locations="locations" :rows="data.layout.rows" :columns="visibleColumns.length" :start-column="startColumn" :level="level" :search="search" :status="status" :selected-key="selectedKey" :show-occupancy="showOverview" @select="selectSlot" @row="openRow"/>
          <div v-if="view === 'elevation'" class="rack-scroll" tabindex="0" role="region" aria-label="Lưới 100 vị trí trong đoạn kệ đang chọn">
            <div class="rack-grid">
              <div class="rack-grid-header"><span>Tầng</span><b v-for="column in visibleColumns" :key="column">{{ String(column).padStart(3, '0') }}</b></div>
              <div v-for="level in cells" :key="level.level" class="rack-grid-level">
                <b class="rack-level">{{ String(level.level).padStart(2, '0') }}</b>
                  <button v-for="slot in level.slots" :key="slot.key" type="button" class="rack-slot" :class="['rack-state-' + (slot.location?.status ?? 'unconfigured'), { dimmed: !slot.matches, chosen: selectedKey === slot.key }]" :aria-pressed="selectedKey === slot.key" :aria-label="`${slot.code}: ${statusLabel(slot.location)}`" :title="`${slot.code} · ${statusLabel(slot.location)}`" @click="selectSlot(slot.key)">
                    <span>{{ String(slot.column).padStart(3, '0') }}</span><small>{{ slot.location?.items.length ? '▣' : slot.location ? '—' : '·' }}</small>
                  </button>
              </div>
            </div>
          </div>
          <div class="rack-legend" aria-label="Chú giải trạng thái toàn kho"><button v-for="(label, key) in rackStatusLabels" :key="key" type="button" :aria-pressed="status === key" @click="status = status === key ? '' : key"><i :class="'rack-state-' + key"/>{{ label }} <b v-if="showOverview">{{ statusCounts[key] }}</b></button></div>
          <p class="rack-hint">* Trống: chưa ghi nhận hàng, không thay thế kiểm kê thực tế.</p>
        </section>
        <aside class="ops-panel rack-detail" aria-live="polite">
          <template v-if="selected">
            <div class="rack-detail-heading"><span class="rack-detail-icon"><Box :size="23"/></span><p class="rack-eyebrow">VỊ TRÍ ĐANG CHỌN</p></div><h3>{{ selected.code }}</h3>
            <span class="rack-detail-status" :class="'rack-state-' + selected.status">{{ statusLabel(selected) }}</span>
            <p v-if="selected.carton" class="rack-carton"><b>Mã Thùng</b><code>{{ selected.carton.code }}</code></p>
            <div class="rack-address"><div><small>Hàng</small><b>{{ String(selected.row).padStart(2, '0') }}</b></div><div><small>Tầng</small><b>{{ String(selected.level).padStart(2, '0') }}</b></div><div><small>Cột</small><b>{{ String(selected.column).padStart(2, '0') }}</b></div></div>
            <div class="rack-capacity"><div><span>Mức chứa theo quy định</span><b>{{ selectedLoad.percent ?? '—' }}{{ selectedLoad.percent !== null ? '%' : '' }}</b></div><div class="rack-capacity-track"><i :style="{ width: `${Math.min(selectedLoad.percent ?? 0, 100)}%` }"/></div><p v-if="selectedLoad.quantity !== null">{{ selectedLoad.quantity.toLocaleString('vi-VN') }} / {{ selectedLoad.capacity }} Thùng</p><p v-else>Khác đơn vị Thùng, chưa quy đổi sức chứa.</p><small v-if="(selectedLoad.percent ?? 0) > 100" class="rack-over-capacity">Vượt sức chứa quy định — cần kiểm tra dữ liệu</small></div>
            <button class="rack-cross-view" type="button" @click="view = view === 'floor' ? 'elevation' : 'floor'">{{ view === 'floor' ? 'Xem mặt đứng dãy này' : 'Xem trên mặt bằng' }}<ArrowUpRight :size="16"/></button>
            <article v-for="item in selected.items" :key="item.id" class="rack-stock">
              <h4>{{ item.skuCode }} · {{ item.skuName }}</h4><p>{{ item.ownerName }}</p>
              <dl><div><dt>Tồn ghi sổ</dt><dd>{{ item.onHand }} {{ item.unit }}</dd></div><div><dt>Khả dụng</dt><dd>{{ item.available }} {{ item.unit }}</dd></div><div><dt>Đã giữ</dt><dd>{{ item.reserved }} {{ item.unit }}</dd></div><div><dt>Không khả dụng</dt><dd>{{ item.unavailable }} {{ item.unit }}</dd></div></dl>
            </article>
            <p v-if="!selected.items.length" class="rack-hint">Vị trí chưa ghi nhận hàng.</p>
          </template>
          <template v-else-if="selectedKey"><h3>Vị trí chưa khai báo</h3><p>Ô này chỉ là tọa độ dự kiến. Chưa có ID vị trí hoặc tồn kho trong cơ sở dữ liệu.</p></template>
          <template v-else><div class="rack-detail-icon"><PackageOpen :size="30"/></div><p class="rack-eyebrow">KHÔNG GIAN LƯU TRỮ</p><h3>Chọn một ô kệ</h3><p class="rack-empty-note">Xem hàng hóa, lượng tồn và sức chứa tại từng vị trí.</p><div class="rack-empty-sketch" aria-hidden="true"><span v-for="n in 12" :key="n" :class="{ active: n === 6 }"/></div><p class="rack-empty-note">Bấm mã dãy K01–K20 để mở mặt đứng.</p></template>
          <small v-if="updatedAt" class="rack-updated">Cập nhật lúc {{ updatedAt }}</small>
        </aside>
      </div>
    </template>
  </section>
</template>

<style scoped>
.rack-segments{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin-top:14px;font-size:12px;color:#60758a}.rack-segments button{border:1px solid #dce5ed;background:#fff;color:#60758a;border-radius:6px;padding:8px 10px;cursor:pointer;font:inherit}.rack-segments button[aria-pressed=true]{background:#233e50;color:#fff;border-color:#233e50}.rack-carton{display:grid;gap:6px;font-size:12px}.rack-carton code{font-size:11px;overflow-wrap:anywhere;color:#087f8c}
.rack-map{display:grid;gap:14px;color:#263c4e;font-size:14px;min-width:0}
.rack-map :is(h2,h3,h4,p){margin:0}.rack-map p{line-height:1.65}.rack-map h3{font-size:16px}
.rack-intro{padding:18px 20px}.rack-heading,.rack-setup{display:flex;align-items:center;justify-content:space-between;gap:16px}.rack-heading h2{display:flex;align-items:center;gap:10px;font-size:20px;letter-spacing:-.03em}.rack-heading h2 svg{color:#087f8c}.rack-heading p,.rack-setup p{color:#738498;margin-top:5px;font-size:13px}.rack-disclaimer{display:flex;align-items:center;gap:7px;color:#738498;font-size:12px;margin-top:10px!important}.rack-disclaimer svg{flex-shrink:0}.rack-setup{padding:16px 20px;border-left:3px solid #d8ab54}
.rack-summary{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.rack-summary>div{display:grid;gap:12px;background:white;border:1px solid #dfe7ee;border-radius:10px;padding:16px 18px;position:relative;overflow:hidden}.rack-summary>div:after{content:'';position:absolute;left:0;top:18px;bottom:18px;width:3px;background:#b6c6d3;border-radius:3px}.rack-summary>div:nth-child(2):after{background:#269e88}.rack-summary>div:nth-child(4):after{background:#d4ac64}.rack-summary span{display:flex;align-items:center;gap:8px;color:#6a7d90;font-size:12px}.rack-summary b{font-size:27px;letter-spacing:-.04em;font-variant-numeric:tabular-nums;line-height:1}.rack-summary small{font-size:15px;color:#8a9aab;font-weight:400}
.rack-controls{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:9px 14px}.rack-view-switch{display:flex;gap:4px;padding:4px;background:#f1f5f7;border-radius:8px}.rack-view-switch button{display:flex;align-items:center;gap:7px;background:transparent;border:0;border-radius:6px;padding:9px 14px;color:#64748b;font:inherit;font-size:13px;cursor:pointer}.rack-view-switch button[aria-pressed=true]{background:#fff;color:#087f8c;box-shadow:0 1px 5px #16395716}.rack-live{display:flex;align-items:center;gap:7px;font-size:11px;color:#738498}.rack-live i{height:6px;width:6px;border-radius:50%;background:#269e88}
.rack-floor-levels{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:7px}.rack-floor-levels button{display:grid;gap:7px;border:1px solid #dfe7ee;background:#fff;border-radius:8px;color:#60758a;padding:11px 8px;min-width:0;cursor:pointer}.rack-floor-levels button[aria-pressed=true]{background:#233e50;color:#fff;border-color:#233e50;box-shadow:0 3px 8px #143b5a18}.rack-floor-levels span{font-size:12px;font-weight:650}.rack-floor-levels small{font-size:10px;font-weight:400;white-space:nowrap}.rack-level-meter{height:3px;border-radius:3px;background:#73849820;overflow:hidden;margin-top:1px}.rack-level-meter>i{display:block;background:#30ad98;height:100%;border-radius:3px}.rack-floor-levels button[aria-pressed=true]>.rack-level-meter{background:#ffffff25}
.rack-rows{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:8px}.rack-rows button{display:grid;gap:5px;text-align:left;background:#fff;color:#60758a;padding:11px;border:1px solid #dfe7ee;border-radius:8px;font-weight:400;min-width:0;cursor:pointer}.rack-rows button[aria-pressed=true]{border-color:#087f8c;background:#edf8f5;color:#087f8c}.rack-rows b{font-size:13px}.rack-rows span,.rack-rows small{font-size:11px;white-space:nowrap}
.rack-workspace{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:16px;align-items:start;min-width:0}.rack-elevation{padding:18px;min-width:0}.rack-toolbar{display:flex;flex-wrap:wrap;gap:12px;align-items:end}.rack-toolbar h3{width:100%;font-size:15px}.rack-title-note{font-size:12px;font-weight:400;color:#8492a6}.rack-filter{margin:0;flex:1;min-width:160px;font-size:12px;font-weight:500;color:#60758a}.rack-filter input,.rack-filter select{margin-top:7px;width:100%;height:40px;padding:8px 10px;border:1px solid #dce5ed;border-radius:7px;background:#fff;color:#344c60;font:inherit}.rack-filter input:focus{border-color:#087f8c}.rack-canvas-meta{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:11px;margin-top:15px;color:#738498}.rack-canvas-meta span:last-child{color:#087f8c}.rack-hint{color:#7b8c9e;margin-top:12px!important;font-size:11px}
.rack-scroll{overflow-x:auto;overscroll-behavior-x:contain;margin-top:18px;padding:4px 3px 10px}.rack-grid{min-width:740px;background:#f6f8fa;border:1px solid #dce4eb;border-radius:9px;padding:16px 12px}.rack-grid-header,.rack-grid-level{display:grid;grid-template-columns:34px repeat(20,minmax(0,1fr));gap:6px;align-items:center}.rack-grid-header{margin-bottom:12px;font-size:10px;text-align:center;color:#738498}.rack-grid-level{margin-bottom:7px;border-bottom:2px solid #c3cfd9;padding-bottom:5px}.rack-grid-level:last-child{margin-bottom:0}.rack-level{text-align:center;color:#60758a;font-size:12px}.rack-slot{min-width:0;min-height:34px;display:grid;align-content:center;gap:5px;padding:5px 2px;font:inherit;font-size:12px;border:1px solid #d3dde6;border-radius:4px;color:#60758a;background:#fff;cursor:pointer}.rack-slot small{font-size:10px;font-weight:400;color:inherit;white-space:nowrap}.rack-state-unconfigured{background:#fafbfc;border:1px dashed #b8c5d6;color:#738498}.rack-state-empty{background:#f8fafb;color:#60758a}.rack-state-occupied{background:#def3eb;color:#186e5d;border-color:#a6d8c9}.rack-state-reserved{background:#fff2d7;color:#8b6316;border-color:#e7c98a}.rack-state-unavailable{background:#fbe6e7;color:#a34753;border-color:#e4b7bf}.rack-slot.dimmed{opacity:.2}.rack-slot.chosen{outline:3px solid #087f8c;outline-offset:1px;opacity:1}
.rack-legend{display:flex;flex-wrap:wrap;gap:7px;margin-top:14px}.rack-legend button{display:flex;align-items:center;gap:6px;border:1px solid #e2e8f0;background:#fff;border-radius:6px;padding:7px 8px;font-size:11px;color:#60758a;font-weight:400;cursor:pointer}.rack-legend button[aria-pressed=true]{border-color:#087f8c;box-shadow:0 0 0 1px #087f8c}.rack-legend i{width:9px;height:9px;border-radius:2px;border:1px solid #cbd5e1}.rack-legend b{font-variant-numeric:tabular-nums;color:#344c60}
.rack-detail{padding:20px;overflow-wrap:anywhere;position:sticky;top:85px;min-width:0}.rack-detail h3{margin:12px 0;font-size:18px;letter-spacing:-.03em}.rack-detail>p{margin-top:10px}.rack-eyebrow{font-size:10px;font-weight:650;letter-spacing:.12em;color:#7b8c9e}.rack-detail-icon{display:grid;place-items:center;width:56px;height:56px;background:#edf6f4;border-radius:12px;color:#269580;margin-bottom:20px}.rack-detail-heading{display:flex;align-items:center;gap:10px}.rack-detail-heading .rack-detail-icon{width:36px;height:36px;margin:0;border-radius:9px}.rack-detail-status{display:inline-flex;align-items:center;border:0;border-radius:5px;padding:5px 8px;font-size:11px;font-weight:600}.rack-address{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:20px 0;border-block:1px solid #edf1f5;padding:14px 0}.rack-address>div{display:grid;gap:6px;text-align:center;border-right:1px solid #edf1f5}.rack-address>div:last-child{border:0}.rack-address small{color:#7b8c9e;font-size:11px}.rack-address b{font-size:19px;font-variant-numeric:tabular-nums}.rack-capacity>div:first-child{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:11px;color:#60758a}.rack-capacity b{font-size:14px;color:#263c4e}.rack-capacity-track{height:6px;background:#edf2f5;border-radius:5px;overflow:hidden;margin:10px 0 7px}.rack-capacity-track i{display:block;height:100%;background:#269e88;border-radius:5px}.rack-capacity p{font-size:12px;color:#60758a}.rack-over-capacity{display:block;margin-top:7px;color:#b42318;font-size:11px}.rack-cross-view{display:flex;width:100%;justify-content:space-between;align-items:center;gap:8px;border:1px solid #d5e5e1;background:#f4faf8;color:#087f8c;font:inherit;font-size:12px;border-radius:7px;padding:10px;margin-top:16px;cursor:pointer}
.rack-stock{border-top:1px solid #e7edf2;margin-top:18px;padding-top:16px}.rack-stock h4{font-size:13px;line-height:1.6}.rack-stock>p{font-size:12px;color:#7b8c9e;margin-top:4px}.rack-stock dl{margin:12px 0 0;display:grid;gap:10px;font-size:12px}.rack-stock dl>div{display:flex;justify-content:space-between;gap:8px}.rack-stock dt{color:#738498}.rack-stock dd{margin:0;text-align:right;font-weight:600}.rack-updated{display:block;border-top:1px solid #edf1f5;padding-top:14px;margin-top:18px;color:#8492a6;font-size:10px}.rack-empty-note{color:#7b8c9e;font-size:12px}.rack-empty-sketch{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;padding:22px 16px;margin:18px 0;background:#f7f9fb;border-radius:9px}.rack-empty-sketch span{height:24px;border:1px solid #dce5ed;background:#fff;border-radius:3px}.rack-empty-sketch .active{background:#d7eee6;border:1px solid #68b7a2;outline:2px solid #087f8c;outline-offset:2px}
.rack-search-results{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:14px;font-size:12px;color:#60758a}.rack-search-results button,.rack-result-list button{background:#edf8f5;border:1px solid #d5e5e1;color:#087f8c;border-radius:5px;padding:6px 8px;font:inherit;font-size:11px;cursor:pointer}.rack-result-list{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:10px}.rack-result-list small{color:#738498}.rack-map :is(button,input,select):focus-visible{outline:3px solid #087f8c;outline-offset:2px}
@media(max-width:1250px){.rack-workspace{grid-template-columns:minmax(0,1fr)}.rack-detail{position:static}.rack-rows{grid-template-columns:repeat(4,minmax(0,1fr))}.rack-floor-levels{grid-template-columns:repeat(5,minmax(0,1fr))}.rack-empty-sketch{max-width:230px}.rack-summary span{font-size:11px}}
@media(max-width:600px){.rack-heading,.rack-setup{align-items:flex-start;flex-direction:column}.rack-summary{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.rack-summary>div{padding:13px}.rack-summary b{font-size:24px}.rack-rows{grid-template-columns:repeat(2,minmax(0,1fr))}.rack-intro,.rack-elevation,.rack-detail,.rack-setup{padding:14px}.rack-heading h2{font-size:18px}.rack-controls{flex-direction:column;align-items:stretch;padding:10px}.rack-view-switch button{flex:1;justify-content:center;padding:9px 5px;font-size:12px}.rack-live{font-size:10px}.rack-floor-levels{display:flex;gap:6px;overflow-x:auto;padding:2px 2px 7px;overscroll-behavior-x:contain}.rack-floor-levels button{flex:0 0 82px;padding:10px 8px}.rack-floor-levels span{font-size:11px}.rack-floor-levels small{font-size:9px}.rack-toolbar{gap:10px}.rack-filter{flex-basis:100%}.rack-title-note{font-size:11px}.rack-disclaimer{font-size:11px}.rack-summary span{font-size:10px}.rack-summary span svg{width:13px}.rack-legend button{font-size:10px}}
</style>
