<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Plus, RefreshCw } from 'lucide-vue-next'
import { createCatalogRecord, type Partner, type Sku, type Supply } from '../catalog/api'
import { getSupplierCatalog } from './supply-api'
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

const props = defineProps<{ supplierId: string }>()
const emit = defineEmits<{ busy: [value: boolean] }>()
const supplier = ref<Partner>(); const skus = ref<Sku[]>([]); const supplies = ref<Supply[]>([])
const loading = ref(true); const error = ref(''); const saveError = ref(''); const notice = ref('')
const adding = ref(false); const busy = ref(false); const search = ref('')
const sku = ref(''); const productName = ref(''); const storageGrade = ref<number | ''>('')
const gradeSizes: Record<number, string> = { 5: 'Thùng rất to', 4: 'Thùng to', 3: 'Thùng vừa', 2: 'Thùng nhỏ', 1: 'Thùng rất nhỏ' }
const productOf = (id: string) => skus.value.find(p => p.id === id)
const filtered = computed(() => supplies.value.filter(s => {
  const product = productOf(s.sku_id)
  return [product?.code, product?.name].join(' ').toLocaleLowerCase('vi').includes(search.value.toLocaleLowerCase('vi'))
}))
const { items: supplyRows, page: supplyPage, pageSize: supplySize } = usePagination(filtered, () => search.value)
async function load(silent: unknown = false) {
  if (silent !== true) loading.value = true
  error.value = ''
  try {
    const data = await getSupplierCatalog(props.supplierId)
    supplier.value = data.supplier; skus.value = data.skus; supplies.value = data.supplies
    if (!data.supplier) error.value = 'Không tìm thấy tổ chức nhà cung cấp của tài khoản này.'
  } catch (e) { error.value = e instanceof Error ? e.message : 'Không tải được mặt hàng cung ứng' }
  finally { loading.value = false }
}
function selectExistingProduct() {
  const existing = skus.value.find(item => item.code === sku.value.trim())
  if (existing) { productName.value = existing.name; storageGrade.value = existing.storageGrade ?? '' }
}
function reset() { sku.value = ''; productName.value = ''; storageGrade.value = ''; saveError.value = ''; adding.value = false }
async function save() {
  if (busy.value || loading.value || error.value || !supplier.value?.active) return
  busy.value = true; emit('busy', true); notice.value = ''; saveError.value = ''
  try {
    const result = await createCatalogRecord('/supply-relationships/by-code', {
      supplier_id: props.supplierId, sku_code: sku.value.trim() || null,
      product_name: productName.value.trim(), storage_grade: storageGrade.value,
    }) as { sku_code: string }
    notice.value = `Đã lưu sản phẩm với mã SKU ${result.sku_code}.`
    reset(); await load()
  } catch (e) { saveError.value = e instanceof Error ? e.message : 'Không lưu được mặt hàng cung ứng' }
  finally { busy.value = false; emit('busy', false) }
}
onMounted(load)
// Keep the explicit retry control stable while an error is being shown.
useLiveRefresh(['catalog'], () => load(true), () => loading.value || busy.value || adding.value || !!error.value)
</script>
<template>
  <section class="supplier-supplies" aria-label="Mặt hàng của nhà cung cấp">
    <div class="supply-toolbar">
      <div><h3>Mặt hàng cung ứng ({{ supplies.length }})</h3><p v-if="supplier">{{ supplier.name }}</p></div>
      <div class="ops-actions"><button type="button" class="ops-button secondary supply-action" aria-label="Làm mới mặt hàng" title="Làm mới mặt hàng" :disabled="loading || busy" @click="load"><RefreshCw :size="19" aria-hidden="true"/></button><button type="button" class="ops-button supply-action" aria-label="Thêm mặt hàng" title="Thêm mặt hàng" :disabled="loading || busy || !!error || !supplier?.active" @click="adding = true"><Plus :size="21" aria-hidden="true"/></button></div>
    </div>
    <p v-if="error" class="ops-alert error" role="alert">{{ error }} <button class="ops-button secondary" :disabled="loading" @click="load">Thử lại</button></p>
    <p v-if="saveError" class="ops-alert error" role="alert">{{ saveError }}</p>
    <p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
    <p v-if="supplier && !supplier.active" class="ops-alert" role="alert">Nhà cung cấp đã ngừng hoạt động; không thể thêm mặt hàng.</p>
    <form v-if="adding" class="module-form supply-form" @submit.prevent="save">
      <p class="module-note">Để trống mã để cấp SKU mới; nhập mã đã có để liên kết cùng sản phẩm.</p>
      <fieldset :disabled="busy"><div class="module-fields">
        <label>Mã SKU (không bắt buộc)<input v-model="sku" maxlength="60" list="supplier-product-codes" placeholder="Tự cấp mã khi lưu hoặc chọn mã đã có" aria-label="Mã SKU cung ứng" autocomplete="off" @change="selectExistingProduct"/><datalist id="supplier-product-codes"><option v-for="s in skus" :key="s.id" :value="s.code">{{ s.name }}</option></datalist></label>
        <label>Tên sản phẩm<input v-model="productName" required minlength="2" maxlength="150" placeholder="Nhập tên sản phẩm" aria-label="Tên sản phẩm cung ứng"/></label>
        <label>Đơn vị tính<input value="Thùng" readonly aria-label="Đơn vị tính cung ứng"/></label>
        <label>Cấp lưu kho<select v-model.number="storageGrade" required aria-label="Cấp lưu kho"><option value="">Chọn cấp</option><option v-for="grade in [5,4,3,2,1]" :key="grade" :value="grade">Cấp {{ grade }} · {{ gradeSizes[grade] }} · Tầng {{ 6-grade }} · 1 Thùng/vị trí</option></select></label>
      </div></fieldset>
      <div class="ops-actions"><button type="button" class="ops-button secondary" :disabled="busy" @click="reset">Hủy thêm mặt hàng</button><button class="ops-button" :disabled="busy || loading || !!error || !supplier?.active">{{ busy ? 'Đang lưu…' : 'Lưu mặt hàng' }}</button></div>
    </form>
    <p v-if="loading" role="status">Đang tải mặt hàng cung ứng…</p>
    <template v-else-if="!error">
      <label class="supply-search">Tìm mặt hàng<input v-model="search" type="search" placeholder="Tìm SKU, tên sản phẩm…" aria-label="Tìm mặt hàng cung ứng"/></label>
      <div class="ops-table-wrap supply-table-scroll" tabindex="0" role="region" aria-label="Bảng mặt hàng cung ứng"><table class="ops-table supply-table"><thead><tr><th>Mã SKU</th><th>Tên sản phẩm</th><th>Đơn vị</th><th>Cấp / tầng lưu kho</th><th>Thùng/vị trí</th></tr></thead><tbody><tr v-for="s in supplyRows" :key="s.id"><td>{{ productOf(s.sku_id)?.code ?? s.sku_id }}</td><td>{{ productOf(s.sku_id)?.name ?? 'Không tải được sản phẩm' }}</td><td>{{ productOf(s.sku_id)?.baseUnit ?? '—' }}</td><td>{{ productOf(s.sku_id)?.storageGrade ? `Cấp ${productOf(s.sku_id)?.storageGrade} · Tầng ${productOf(s.sku_id)?.storageLevels?.join('–')}` : 'Chưa phân cấp' }}</td><td>{{ productOf(s.sku_id)?.positionCapacity ?? '—' }}</td></tr><tr v-if="!filtered.length"><td colspan="5" class="ops-empty">{{ search ? 'Không có mặt hàng phù hợp.' : 'Nhà cung cấp chưa có mặt hàng cung ứng.' }}</td></tr></tbody></table></div>
      <PaginationBar v-model:page="supplyPage" v-model:page-size="supplySize" :total="filtered.length" label="cung ứng" :disabled="busy"/>
    </template>
  </section>
</template>
<style scoped>
.supply-toolbar .supply-action{width:44px;height:44px;min-height:44px;padding:0;flex:0 0 44px;display:inline-flex;align-items:center;justify-content:center}.supply-toolbar .supply-action:focus-visible{outline:3px solid #087f8c;outline-offset:3px}
.supplier-supplies{min-width:0}.supply-toolbar{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:18px}.supply-toolbar h3{margin:0;font-size:17px}.supply-toolbar p{font-size:14px;color:#64748b;margin:6px 0 0}.supply-toolbar .ops-actions{flex-wrap:wrap}.supply-form{padding:16px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;margin:16px 0}.supply-form fieldset{margin:0;padding:0;border:0;min-width:0}.supply-form label{font-size:14px}.supply-form input,.supply-form select{font-size:14px;min-height:42px}.supply-search{display:flex;align-items:center;gap:12px;color:#64748b;font-size:14px;margin:16px 0}.supply-search input{height:42px;width:280px;max-width:100%;padding:0 12px;border:1px solid #dbe3ed;border-radius:8px;font:inherit}.supply-table{table-layout:fixed;white-space:normal}.supply-table th:nth-child(1){width:18%}.supply-table th:nth-child(2){width:32%}.supply-table th:nth-child(3){width:10%}.supply-table th:nth-child(4){width:26%}.supply-table th:nth-child(5){width:14%}.supply-table td,.supply-table th{white-space:normal;overflow-wrap:anywhere;line-height:1.7}.supply-table td{font-size:14px}.supply-table th{font-size:11px}@media(max-width:600px){.supply-table{min-width:650px}.supply-table-scroll{max-width:100%}.supply-search{align-items:stretch;flex-direction:column;gap:6px}.supply-search input{width:100%}.supply-toolbar .ops-actions{width:100%}.supply-toolbar button{flex:1;justify-content:center}.supply-form .module-fields{grid-template-columns:1fr}}
</style>
