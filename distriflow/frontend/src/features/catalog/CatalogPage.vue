<script setup lang="ts">
import { computed, ref, defineAsyncComponent } from 'vue'
import { Plus, RefreshCw } from 'lucide-vue-next'
import { useCatalog } from './useCatalog'
import { can } from '../../app/access'
import { warehouseConfigurationError } from '../../shared/warehouse'
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'

type Section = 'skus' | 'locations'
const { partners, skus, warehouses, loading, error, load } = useCatalog()
const section = ref<Section>('skus')
const search = ref('')
const LocationManagementMap = defineAsyncComponent(() => import('./LocationManagementMap.vue'))
const warehouseError = computed(() => warehouseConfigurationError(warehouses.value))
const tabs: { id: Section; label: string }[] = [{ id: 'skus', label: 'Sản phẩm' }, { id: 'locations', label: 'Vị trí kho' }]
const nameOf = (id: string) => partners.value.find(p => p.id === id)?.name ?? id
const rows = computed(() => skus.value.map(s => [s.code, s.name, s.baseUnit,
  s.storageGrade ? `Cấp ${s.storageGrade} · Tầng ${s.storageLevels?.join('–')} · ${s.positionCapacity} Thùng/vị trí` : 'Chưa phân cấp', nameOf(s.ownerId)])
  .filter(row => row.join(' ').toLowerCase().includes(search.value.toLowerCase())))
const columns = ['Mã SKU', 'Tên hàng', 'Đơn vị', 'Lưu kho', 'Kho / chủ sở hữu']
const { items: catalogRows, page: catalogPage, pageSize: catalogSize } = usePagination(rows, () => [search.value, section.value])
</script>

<template>
  <div class="ops-page-heading">
    <div><h1>Danh mục & vị trí</h1></div>
    <button class="ops-button secondary" :disabled="loading" @click="load"><RefreshCw :size="15"/> Làm mới</button>
  </div>
  <div class="module-tabs">
    <button v-for="tab in tabs" :key="tab.id" :class="{ active: section === tab.id }" @click="section = tab.id; search = ''">{{ tab.label }}</button>
  </div>
  <p v-if="!loading && !error && warehouseError && can('catalog.manage')" class="ops-alert">{{ warehouseError }}</p>
  <div v-if="error" class="ops-alert error catalog-error" role="alert"><span>{{ error }}</span><button class="ops-button secondary" :disabled="loading" @click="load">Thử lại</button></div>
  <p v-if="loading" class="ops-loading">Đang tải danh mục…</p>
  <div v-else-if="!error" class="catalog-content">
    <template v-if="section === 'locations'">
      <LocationManagementMap v-if="can('catalog.manage') && !warehouseError"/>
      <p v-else-if="!can('catalog.manage')" class="ops-alert error" role="alert">Bạn không có quyền quản lý vị trí.</p>
    </template>
    <section v-else class="ops-panel">
      <div class="ops-panel-heading catalog-toolbar"><h2>Sản phẩm ({{ rows.length }})</h2>
        <div class="catalog-tools">
          <input v-model="search" class="catalog-search" type="search" placeholder="Tìm mã, tên hàng…" aria-label="Tìm danh mục"/>
          <RouterLink v-if="can('catalog.manage')" class="ops-button" to="/admin/accounts?group=supplier"><Plus :size="16" aria-hidden="true"/> Khai báo hàng cung ứng</RouterLink>
        </div>
      </div>
      <div class="ops-table-wrap catalog-table-scroll" role="region" aria-label="Bảng sản phẩm" tabindex="0"><table class="ops-table catalog-table catalog-products">
        <thead><tr><th v-for="column in columns" :key="column">{{ column }}</th></tr></thead>
        <tbody><tr v-for="(row,i) in catalogRows" :key="i"><td v-for="(cell,j) in row" :key="j">{{ cell }}</td></tr>
          <tr v-if="!rows.length"><td :colspan="columns.length" class="ops-empty">{{ search ? 'Không tìm thấy kết quả phù hợp.' : 'Chưa có dữ liệu.' }}</td></tr>
        </tbody>
      </table></div><PaginationBar v-model:page="catalogPage" v-model:page-size="catalogSize" :total="rows.length" label="danh mục"/>
    </section>
  </div>
</template>

<style scoped>
.catalog-content{display:grid;gap:18px;min-width:0}.catalog-content>.ops-panel{min-width:0}.catalog-toolbar{flex-wrap:wrap;gap:16px;padding:20px 24px}.catalog-toolbar h2{font-size:18px;flex-shrink:0}.catalog-tools{display:flex;align-items:center;flex-wrap:wrap;gap:12px;min-width:0}.catalog-search{width:240px;max-width:100%;height:40px;margin:0;padding:0 12px;border:1px solid #dbe3ed;border-radius:8px;background:#fff;font:inherit;font-size:14px}.catalog-tools .ops-button{min-height:40px}.catalog-table{table-layout:fixed;white-space:normal}.catalog-table th{font-size:11px;line-height:1.6;overflow-wrap:anywhere}.catalog-table td{font-size:14px;line-height:1.7;white-space:normal;overflow-wrap:anywhere;vertical-align:top}.catalog-products th:nth-child(1){width:16%}.catalog-products th:nth-child(2){width:29%}.catalog-products th:nth-child(3){width:9%}.catalog-products th:nth-child(4){width:27%}.catalog-products th:nth-child(5){width:19%}.catalog-products td:first-child{font-variant-numeric:tabular-nums;color:#087f8c;font-weight:600}.catalog-products td:nth-child(2){color:#263c4e;font-weight:500}.catalog-table-scroll:focus-visible{outline:3px solid #087f8c;outline-offset:-3px}.catalog-error{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media(max-width:767px){.catalog-toolbar{padding:16px;align-items:stretch}.catalog-tools{width:100%}.catalog-search{width:100%}.catalog-tools .ops-button{width:100%;justify-content:center}.catalog-table{min-width:720px}.catalog-table-scroll{max-width:100%;overscroll-behavior-x:contain}}
</style>
