<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '../../shared/api/client'
interface Product { id: string; code: string; name: string; unit: string; available: number }
const products = ref<Product[]>([]); const loading = ref(true); const error = ref(''); const search = ref('')
const rows = computed(() => products.value.filter(p => `${p.code} ${p.name}`.toLocaleLowerCase('vi').includes(search.value.toLocaleLowerCase('vi'))))
async function load() { loading.value = true; error.value = ''; try { products.value = await api<Product[]>('/inventory/availability') } catch(e) { error.value = e instanceof Error ? e.message : 'Không tải được danh mục' } finally { loading.value = false } }
onMounted(load)
</script>
<template>
  <div class="ops-page-heading"><div><h1>Sản phẩm từ kho</h1><p>Danh mục và lượng khả dụng để đại lý gửi yêu cầu nhận hàng. Kho duyệt trước khi giữ hàng.</p></div><div class="ops-actions"><button class="ops-button secondary" :disabled="loading" @click="load">Làm mới</button><RouterLink class="ops-button" to="/retailer/outbounds">Yêu cầu nhận hàng</RouterLink></div></div>
  <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p><p v-if="loading" class="ops-loading">Đang tải sản phẩm…</p>
  <section v-else class="ops-panel"><div class="ops-panel-heading"><h2>Danh mục cung cấp cho đại lý</h2><input v-model="search" class="ops-compact-input" aria-label="Tìm sản phẩm" placeholder="Tìm mã, tên hàng…"/></div><div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>Mã SKU</th><th>Tên sản phẩm</th><th>Đơn vị</th><th>Khả dụng</th></tr></thead><tbody><tr v-for="p in rows" :key="p.id"><td>{{ p.code }}</td><td>{{ p.name }}</td><td>{{ p.unit }}</td><td>{{ p.available }}</td></tr><tr v-if="!rows.length"><td colspan="4" class="ops-empty">Chưa có sản phẩm phù hợp.</td></tr></tbody></table></div><p class="module-note module-pad">Khả dụng có thể thay đổi; gửi yêu cầu chưa giữ hàng. Không hiển thị chứng từ hoặc lịch sử của đại lý khác.</p></section>
</template>
