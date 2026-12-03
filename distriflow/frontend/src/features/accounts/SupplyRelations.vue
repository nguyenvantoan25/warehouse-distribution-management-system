<script setup lang="ts">
import { ref } from 'vue'
import { useCatalog } from '../catalog/useCatalog'
import { createCatalogRecord } from '../catalog/api'
const { partners, skus, supplies, suppliers, load, error, loading } = useCatalog()
const supplier = ref(''); const sku = ref(''); const notice = useNotice(); const saveError = useNotice(); const busy = ref(false)
const productName = ref('')
const storageGrade = ref<number | ''>('')
const nameOf = (id: string) => partners.value.find(p => p.id === id)?.name ?? id
async function save() {
  if (busy.value) return
  busy.value = true; notice.value = ''; saveError.value = ''
  try {
    await createCatalogRecord('/supply-relationships/by-code', { supplier_id: supplier.value, sku_code: sku.value.trim(), product_name: productName.value.trim(), storage_grade: storageGrade.value })
    sku.value = ''; productName.value = ''; storageGrade.value = ''; await load(); notice.value = 'Đã lưu mặt hàng vào danh mục kho và cấp mã cho nhà cung cấp gửi phiếu nhập.'
  } catch (e) { saveError.value = e instanceof Error ? e.message : 'Không lưu được quan hệ cung ứng' }
  finally { busy.value = false }
}
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
const { items: supplyRows, page: supplyPage, pageSize: supplySize } = usePagination(supplies)
import { useNotice } from '../../shared/feedback/notifications'
</script>
<template>
  <section class="ops-panel module-form">
    <h2>Quan hệ cung ứng theo SKU</h2><p class="module-note">Nhà cung cấp chỉ được tạo phiếu nhập cho các SKU đã khai báo.</p>
    <p v-if="error || saveError" class="ops-alert error" role="alert">{{ error || saveError }}</p><p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
    <p v-if="loading" class="ops-loading">Đang tải quan hệ cung ứng…</p>
    <form @submit.prevent="save"><div class="module-fields">
      <label>Nhà cung cấp<select v-model="supplier" required aria-label="Nhà cung cấp"><option value="">Chọn nhà cung cấp</option><option v-for="p in suppliers.filter(p => p.active)" :key="p.id" :value="p.id">{{ p.name }}</option></select></label>
      <label>Mã SKU<input v-model="sku" required maxlength="60" list="supply-sku-codes" placeholder="Nhập mã SKU" aria-label="Mã SKU cung ứng" autocomplete="off"/><datalist id="supply-sku-codes"><option v-for="s in skus" :key="s.id" :value="s.code">{{ s.name }}</option></datalist></label>
      <label>Tên sản phẩm<input v-model="productName" required minlength="2" maxlength="150" placeholder="Nhập tên sản phẩm" aria-label="Tên sản phẩm cung ứng"/></label>
      <label>Đơn vị tính<input value="Thùng" readonly aria-label="Đơn vị tính cung ứng"/></label>
      <label>Cấp lưu kho<select v-model.number="storageGrade" required aria-label="Cấp lưu kho"><option value="">Chọn cấp</option><option v-for="grade in [5,4,3,2,1]" :key="grade" :value="grade">Cấp {{ grade }} · Tầng {{ (5-grade)*2+1 }}–{{ (5-grade)*2+2 }} · {{ 1000-grade*100 }} Thùng/vị trí</option></select></label>
    </div><button class="ops-button" :disabled="busy || loading">Lưu quan hệ cung ứng</button></form>
    <div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>Nhà cung cấp</th><th>Mã SKU</th><th>Tên sản phẩm</th><th>Đơn vị tính</th><th>Cấp / tầng lưu kho</th><th>Thùng/vị trí</th></tr></thead><tbody><tr v-for="s in supplyRows" :key="s.id"><td>{{ nameOf(s.supplier_id) }}</td><td>{{ skus.find(k => k.id === s.sku_id)?.code ?? s.sku_id }}</td><td>{{ skus.find(k => k.id === s.sku_id)?.name ?? 'Không tải được sản phẩm' }}</td><td>{{ skus.find(k => k.id === s.sku_id)?.baseUnit ?? '—' }}</td><td>{{ skus.find(k => k.id === s.sku_id)?.storageGrade ? `Cấp ${skus.find(k => k.id === s.sku_id)?.storageGrade} · Tầng ${skus.find(k => k.id === s.sku_id)?.storageLevels?.join('–')}` : 'Chưa phân cấp' }}</td><td>{{ skus.find(k => k.id === s.sku_id)?.positionCapacity ?? '—' }}</td></tr><tr v-if="!loading && !supplies.length"><td colspan="6" class="ops-empty">Chưa khai báo mặt hàng cung ứng.</td></tr></tbody></table></div><PaginationBar v-model:page="supplyPage" v-model:page-size="supplySize" :total="supplies.length" label="cung ứng"/>
  </section>
</template>
