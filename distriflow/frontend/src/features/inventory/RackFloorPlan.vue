<script setup lang="ts">
import { computed } from 'vue'
import { Package, LockKeyhole, TriangleAlert, Minus, CircleDashed, ArrowUpRight, MoveHorizontal } from 'lucide-vue-next'
import type { RackLocation } from './rack-api'
import { coordinateKey, locationLoad, matchesRack, rackStatusLabels, suggestedCode } from './rack-map'

const props = withDefaults(defineProps<{
  locations: Map<string, RackLocation>; rows: number; columns: number; startColumn: number; level: number
  search: string; status: string; selectedKey: string; showOccupancy?: boolean
}>(), { showOccupancy: true })
const emit = defineEmits<{ select: [key: string]; row: [number: number] }>()
const icons = { occupied: Package, reserved: LockKeyhole, unavailable: TriangleAlert, empty: Minus, unconfigured: CircleDashed }
const racks = computed(() => Array.from({ length: props.rows }, (_, r) => ({
  row: r + 1,
  slots: Array.from({ length: props.columns }, (_, c) => {
    const key = coordinateKey(r + 1, props.level, c + props.startColumn)
    const location = props.locations.get(key)
    const state: keyof typeof rackStatusLabels = location?.status ?? 'unconfigured'
    return { key, column: c + props.startColumn, location, state, load: locationLoad(location, props.level),
      code: location?.code ?? suggestedCode(r + 1, props.level, c + props.startColumn),
      matches: matchesRack(location, props.search, props.status) }
  }),
})))
</script>

<template>
  <div class="rack-scroll floor-scroll" tabindex="0" role="region" :aria-label="`Mặt bằng 2D tầng ${level}, ${rows * columns} vị trí`">
    <div class="warehouse-floor">
      <div class="floor-caption"><div><span>SƠ ĐỒ LƯU TRỮ</span><b>Mặt bằng tầng {{ String(level).padStart(2, '0') }}</b></div><span class="floor-plan-badge">{{ rows }} dãy · {{ rows * columns }} vị trí</span></div>
      <div class="floor-columns"><span>DÃY KỆ</span><span v-for="column in columns" :key="column">{{ String(column + startColumn - 1).padStart(3, '0') }}</span></div>
      <template v-for="rack in racks" :key="rack.row">
        <div class="floor-rack" :class="{ 'floor-rack-selected': selectedKey.startsWith(`${rack.row}:`) }">
          <button type="button" class="floor-row-label" :aria-label="`Xem mặt đứng hàng ${String(rack.row).padStart(2, '0')}`" @click="emit('row', rack.row)">
            <b>K{{ String(rack.row).padStart(2, '0') }} <ArrowUpRight :size="12"/></b><small v-if="showOccupancy">{{ rack.slots.filter(s => s.location?.items.length).length }}/{{ columns }} ô</small>
          </button>
          <div class="floor-beam">
            <button v-for="slot in rack.slots" :key="slot.key" type="button" class="rack-slot floor-slot"
              :class="['rack-state-' + slot.state, { dimmed: !slot.matches, chosen: selectedKey === slot.key }]"
              :aria-pressed="selectedKey === slot.key" :aria-label="`${slot.code}: ${rackStatusLabels[slot.state]}`"
              :title="`${slot.code} · ${rackStatusLabels[slot.state]}${slot.load.quantity !== null ? ` · ${slot.load.quantity} Thùng` : ''}`" @click="emit('select', slot.key)">
              <span class="floor-slot-top"><b>{{ String(slot.column).padStart(3, '0') }}</b><component :is="icons[slot.state]" :size="11" aria-hidden="true"/></span>
            </button>
          </div>
        </div>
        <div v-if="rack.row < rows" class="floor-aisle" aria-hidden="true"><span/><MoveHorizontal :size="13"/> LỐI ĐI <span/></div>
      </template>
      <div class="floor-footnote"><span><Package :size="14"/> Mỗi ô: 1 Thùng</span><span>Bố cục minh họa · kệ đơn</span></div>
    </div>
  </div>
</template>

<style scoped>
.floor-scroll{max-height:720px;overflow:auto;overscroll-behavior-x:contain;margin-top:16px;padding:4px 3px 10px;border-radius:12px}
.warehouse-floor{min-width:740px;padding:14px;background:#f6f8fa;background-image:radial-gradient(#d8e0e7 .7px,transparent .7px);background-size:18px 18px;border:1px solid #dce4eb;border-radius:12px;box-shadow:inset 0 0 0 5px #fff}
.floor-caption{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px}.floor-caption>div{display:grid;gap:5px}.floor-caption span{font-size:10px;letter-spacing:.1em;color:#738499}.floor-caption b{font-size:16px;color:#263c4e;font-weight:650}.floor-caption .floor-plan-badge{background:#e6eef3;border:1px solid #d6e2e9;padding:7px 10px;border-radius:6px;letter-spacing:0;color:#4f677b;font-size:11px}
.floor-columns{display:grid;grid-template-columns:74px repeat(20,minmax(0,1fr));gap:5px;margin:0 6px 9px 0;text-align:center;font-size:10px;font-weight:600;color:#7d8da0}.floor-columns>span:first-child{text-align:left}
.floor-rack{display:grid;grid-template-columns:68px minmax(0,1fr);gap:6px;align-items:center;margin-bottom:5px}.floor-row-label{display:grid;gap:5px;text-align:left;border:0;background:transparent;color:#314e64;padding:6px 0;cursor:pointer;border-radius:5px}.floor-row-label b{display:flex;align-items:center;gap:3px;font-size:14px}.floor-row-label small{font-size:10px;color:#74869a;font-weight:400}.floor-row-label:hover{color:#087f8c}.floor-row-label:focus-visible{outline:2px solid #087f8c;outline-offset:2px}.floor-rack-selected .floor-row-label b{color:#087f8c}
.floor-beam{display:grid;grid-template-columns:repeat(20,minmax(0,1fr));gap:3px;padding:4px;background:#e3eaf0;border-top:2px solid #9cabb9;border-bottom:2px solid #9cabb9;border-radius:5px;box-shadow:0 2px 0 #d1dae3}
.floor-slot{--slot-ink:#7d8c9a;min-width:0;min-height:32px;display:flex;flex-direction:column;justify-content:center;gap:5px;border:1px solid #d3dde6;border-radius:4px;padding:3px;color:#6a7d90;background:#fff;font:inherit;cursor:pointer;transition:transform .12s,box-shadow .12s,opacity .12s}
.floor-slot-top{display:flex;flex-direction:column;justify-content:space-between;align-items:center;gap:2px}.floor-slot-top b{font-size:10px;opacity:.8;font-weight:600}.floor-slot-value{font-size:11px;line-height:1.2;font-weight:650;text-align:left}.slot-meter{height:3px;width:100%;background:#00000008;border-radius:3px;overflow:hidden}.slot-meter i{display:block;height:100%;background:var(--slot-ink);border-radius:3px}
.floor-slot:hover{transform:translateY(-2px);box-shadow:0 3px 8px #16374a22}.rack-state-occupied{--slot-ink:#169b86;background:#def3eb;color:#186e5d;border-color:#a6d8c9}.rack-state-reserved{--slot-ink:#c18b18;background:#fff2d7;color:#8b6316;border-color:#e7c98a}.rack-state-unavailable{--slot-ink:#cd6570;background:#fbe6e7;color:#a34753;border-color:#e4b7bf}.rack-state-unconfigured{background:#f4f6f9;color:#8593a5;border:1px dashed #aebdce}.floor-slot.dimmed{opacity:.2}.floor-slot.chosen{outline:3px solid #087f8c;outline-offset:2px;box-shadow:0 0 0 5px #087f8c15;opacity:1}.floor-slot:focus-visible{outline:3px solid #172b3a;outline-offset:2px}
.floor-aisle{display:flex;align-items:center;justify-content:center;gap:10px;min-height:30px;margin:8px 5px 10px 74px;padding:5px 10px;background:#eaf0f5;border:1px dashed #ccd8e2;border-radius:5px;color:#71869a;font-size:10px;letter-spacing:.12em}.floor-aisle>span{height:1px;border-top:1px dashed #bbcbd8;flex:1}.floor-footnote{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:20px 0 0 74px;font-size:10px;color:#74869a}.floor-footnote>span:first-child{display:flex;align-items:center;gap:5px}
@media(prefers-reduced-motion:reduce){.floor-slot{transition:none}}
</style>
