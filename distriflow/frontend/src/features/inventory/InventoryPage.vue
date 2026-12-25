<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { RefreshCw, Package } from 'lucide-vue-next'
import { can } from '../../app/access'
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
import { useNotice } from '../../shared/feedback/notifications'
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'
import { getBalances, holdStock, type Balance } from './api'
import RackMap from './RackMap.vue'

const balances = ref<Balance[]>([])
const loading = ref(true); const busy = ref(false); const notice = useNotice()
const search = ref(''); const tab = ref<'balances' | 'rack'>('balances')
const selectedId = ref(''); const quantity = ref(1); const release = ref(false); const reason = ref('')
const filtered = computed(() => balances.value.filter(balance => `${balance.skuCode} ${balance.skuName} ${balance.ownerName}`.toLowerCase().includes(search.value.toLowerCase())))
const { items: balanceRows, page: balancePage, pageSize: balanceSize } = usePagination(filtered, () => search.value)

async function load(silent: unknown = false) {
  if (silent !== true) loading.value = true
  try { balances.value = await getBalances() }
  catch (e) { notice.value = e instanceof Error ? e.message : 'Không thể tải tồn kho' }
  finally { loading.value = false }
}
async function save() {
  busy.value = true; notice.value = ''
  try {
    await holdStock({ balance_id: selectedId.value, quantity: Number(quantity.value), release: release.value, reason: reason.value })
    await load(); notice.value = 'Đã cập nhật trạng thái khóa hàng.'; reason.value = ''
  } catch (e) { notice.value = e instanceof Error ? e.message : 'Không thể cập nhật' }
  finally { busy.value = false }
}
onMounted(load)
useLiveRefresh(['inventory', 'catalog'], () => load(true), () => loading.value || busy.value)
</script>

<template>
  <div class="ops-page-heading">
    <div><h1>Tồn kho</h1></div>
    <button class="ops-button secondary" :disabled="loading || busy" @click="load"><RefreshCw :size="15"/> Làm mới</button>
  </div>
  <p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
  <div class="module-tabs">
    <button v-if="can('inventory.manage')" :class="{ active: tab === 'rack' }" @click="tab = 'rack'">Bản đồ 10.000 vị trí</button>
    <button :class="{ active: tab === 'balances' }" @click="tab = 'balances'">Số dư tồn kho</button>
  </div>
  <RackMap v-if="tab === 'rack' && can('inventory.manage')"/>
  <p v-else-if="loading" class="ops-loading">Đang tải tồn kho…</p>
  <template v-else>
    <section v-if="tab === 'balances'" class="ops-panel">
      <div class="ops-panel-heading">
        <h2><Package :size="17"/> {{ balances.length }} dòng tồn theo chủ hàng / SKU / vị trí</h2>
        <input v-model="search" class="ops-compact-input" aria-label="Tìm tồn kho" placeholder="Tìm SKU, chủ hàng…"/>
      </div>
      <div class="ops-table-wrap">
        <table class="ops-table">
          <thead><tr><th>SKU / tên hàng</th><th>Chủ hàng</th><th>Vị trí</th><th>Đơn vị</th><th>Tồn ghi sổ</th><th>Khả dụng</th><th>Đã giữ</th><th>Không khả dụng</th><th v-if="can('inventory.manage')">Thao tác</th></tr></thead>
          <tbody>
            <tr v-for="b in balanceRows" :key="b.id">
              <td>{{ b.skuCode }}<small class="module-cell-note">{{ b.skuName }}</small></td>
              <td>{{ b.ownerName }}</td><td>{{ b.locationCode }}</td><td>{{ b.unit }}</td>
              <td>{{ b.onHand }}</td><td>{{ b.available }}</td><td>{{ b.reserved }}</td><td>{{ b.unavailable }}</td>
              <td v-if="can('inventory.manage')"><button class="module-code-button" @click="selectedId = b.id">Khóa / mở khóa</button></td>
            </tr>
            <tr v-if="!filtered.length"><td :colspan="can('inventory.manage') ? 9 : 8" class="ops-empty">Chưa có tồn kho phù hợp.</td></tr>
          </tbody>
        </table>
      </div>
      <PaginationBar v-model:page="balancePage" v-model:page-size="balanceSize" :total="filtered.length" label="tồn kho" :disabled="loading || busy"/>
    </section>
    <form v-if="selectedId && can('inventory.manage')" class="ops-panel module-form module-detail" @submit.prevent="save">
      <h2>Khóa / mở khóa hàng · {{ balances.find(b => b.id === selectedId)?.skuCode }}</h2>
      <div class="module-fields">
        <label>Thao tác<select v-model="release"><option :value="false">Khóa lượng khả dụng</option><option :value="true">Mở khóa lượng không khả dụng</option></select></label>
        <label>Số lượng<input v-model.number="quantity" type="number" min="1" required/></label>
        <label>Lý do<input v-model="reason" minlength="3" maxlength="500" required/></label>
      </div>
      <p class="module-note">Không khóa chồng lên lượng đã giữ cho đơn xuất.</p>
      <div class="ops-actions"><button class="ops-button" :disabled="busy">Lưu thay đổi</button><button class="ops-button secondary" type="button" @click="selectedId = ''">Đóng</button></div>
    </form>
  </template>
</template>
