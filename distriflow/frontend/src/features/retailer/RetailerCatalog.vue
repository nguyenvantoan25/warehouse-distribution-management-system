<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { computed, onMounted, ref } from 'vue'
import { Search, FilePlus2, RefreshCw, PackageSearch } from 'lucide-vue-next'
import { can } from '../../app/access'
import { getRetailerProducts, type RetailerProduct } from './api'
import { useOutboundDraft } from './outboundDraft'
import ProductOutboundDialog from './ProductOutboundDialog.vue'

const draft = useOutboundDraft()
const products = ref<RetailerProduct[]>([])
const loading = ref(true)
const error = useNotice('error')
const search = ref('')
const notice = useNotice()
const draftError = ref('')
const selectedProduct = ref<RetailerProduct | null>(null)
const photos = ['/retailer/racks.jpg', '/retailer/warehouse.jpg', '/retailer/aisle.jpg']
const rows = computed(() => products.value.filter(p => `${p.code} ${p.name}`.toLocaleLowerCase('vi').includes(search.value.trim().toLocaleLowerCase('vi'))))
const availableCount = computed(() => products.value.filter(p => p.available > 0).length)
async function load(silent: unknown = false) {
  silent = silent === true;
  if (!silent) loading.value = true; error.value = ''
  try { products.value = await getRetailerProducts() }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không tải được danh mục sản phẩm' }
  finally { loading.value = false }
}
function added(quantity: number) {
  notice.value = ''; draftError.value = ''
  notice.value = `Đã thêm ${quantity} Thùng ${selectedProduct.value?.name ?? ''} vào phiếu đang soạn. Chưa gửi lên kho.`
  selectedProduct.value = null
}
onMounted(load)
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
const { items: productRows, page: productPage, pageSize: productSize } = usePagination(rows, () => search.value)
import { useNotice } from '../../shared/feedback/notifications'
useLiveRefresh(['inventory', 'catalog'], () => load(true), () => loading.value || !!selectedProduct.value)
</script>

<template>
  <section class="retailer-intro">
    <div><h1>Lập phiếu xuất từ danh mục kho</h1></div>
  </section>
  <section class="retailer-hero" aria-labelledby="retailer-hero-title">
    <img src="/retailer/warehouse.jpg" alt="Không gian kho hàng minh họa" fetchpriority="high"/>
    <div class="retailer-hero-content"><h2 id="retailer-hero-title">Chủ động yêu cầu xuất, theo dõi xử lý tại kho</h2><a href="#retailer-products">Xem sản phẩm</a></div>
  </section>
  <section id="retailer-products" class="retailer-products" aria-labelledby="retailer-products-title" :aria-busy="loading">
    <p v-if="notice" class="ops-alert" role="status">{{ notice }} <RouterLink :to="{ path: '/retailer/outbounds', query: { tab: 'draft' } }" class="ops-text-link">Xem phiếu đang soạn</RouterLink></p>
    <p v-if="draftError" class="ops-alert error" role="alert">{{ draftError }}</p>
    <div class="retailer-catalog-heading">
      <div><h2 id="retailer-products-title">Danh mục sản phẩm</h2><p v-if="!loading && !error">{{ products.length }} sản phẩm trong danh mục · {{ availableCount }} sản phẩm còn hàng</p><p v-else>{{ loading ? 'Đang cập nhật dữ liệu từ kho…' : 'Chưa tải được số lượng sản phẩm' }}</p></div>
      <div class="retailer-catalog-tools"><label class="retailer-search"><Search :size="17"/><input v-model="search" type="search" aria-label="Tìm sản phẩm" placeholder="Tìm sản phẩm…"/></label><button class="retailer-icon" aria-label="Làm mới sản phẩm" :disabled="loading" @click="load"><RefreshCw :size="18"/></button></div>
    </div>
    <div v-if="error" class="retailer-feedback" role="alert"><PackageSearch :size="32"/><h3>Chưa tải được danh mục</h3><p>{{ error }}</p><button class="ops-button" @click="load">Thử lại</button></div>
    <div v-else-if="loading" class="retailer-product-grid" role="status" aria-label="Đang tải sản phẩm"><div v-for="n in 4" :key="n" class="retailer-skeleton"><div/><span/><span/></div></div>
    <div v-else-if="!rows.length" class="retailer-feedback"><PackageSearch :size="36"/><h3>{{ search ? 'Không tìm thấy sản phẩm' : 'Danh mục đang trống' }}</h3><p>{{ search ? 'Thử tìm bằng mã SKU hoặc tên hàng khác.' : 'Chưa có sản phẩm được cấp.' }}</p><button v-if="search" class="ops-button secondary" @click="search = ''">Xóa tìm kiếm</button></div>
    <div v-else class="retailer-product-grid">
      <article v-for="(product,index) in productRows" :key="product.id" class="retailer-product-card" :aria-label="product.code">
        <button class="retailer-product-select" :aria-label="`Chọn ${product.name} để lập phiếu xuất`" :disabled="!can('outbound.create') || product.available < 1 || draft.locked" @click="selectedProduct = product">
          <div class="retailer-product-photo"><img :src="photos[index % photos.length]" alt="" loading="lazy"/><span>Hàng từ kho</span><small>Ảnh kho minh họa</small></div>
          <div class="retailer-product-info"><p class="retailer-sku">{{ product.code }}</p><h3>{{ product.name }}</h3><div class="retailer-product-bottom"><div><p class="retailer-availability">{{ product.available.toLocaleString('vi-VN') }} {{ product.unit }}</p><p class="retailer-stock">Khả dụng tại kho</p></div><span class="retailer-add"><FilePlus2 :size="18"/> Chọn số lượng</span></div></div>
        </button>
      </article>
    </div>
    <PaginationBar v-if="!error && !loading" v-model:page="productPage" v-model:page-size="productSize" :total="rows.length" label="sản phẩm"/>
  </section>
  <ProductOutboundDialog v-if="selectedProduct" :product="selectedProduct" @close="selectedProduct = null" @added="added"/>
</template>

<style scoped>
.retailer-intro{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;margin-bottom:24px}.retailer-intro h1{font-size:24px;letter-spacing:-.04em;line-height:1.4;margin:0;color:#0f172a}.retailer-intro p{font-size:14px;line-height:1.7;color:#64748b;margin:3px 0 0}.retailer-source{display:flex;align-items:center;gap:8px;flex-shrink:0;padding:8px 12px;border-radius:12px;border:1px solid #a7f3d0;background:#ecfdf5;color:#047857;font-size:13px;font-weight:700}
.retailer-hero{position:relative;isolation:isolate;min-height:252px;border-radius:16px;overflow:hidden;background:#0f172a;color:white;display:flex;align-items:center;padding:32px 40px;margin-bottom:24px}.retailer-hero>img{position:absolute;inset:0;z-index:-2;height:100%;width:100%;object-fit:cover;object-position:center 52%;opacity:.35}.retailer-hero::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,#02061750,#02061710);z-index:-1}.retailer-hero-content{max-width:610px}.retailer-hero-content>span{font-size:13px;font-weight:800;letter-spacing:.16em;color:#34d399}.retailer-hero h2{font-size:30px;line-height:1.25;letter-spacing:-.025em;margin:10px 0 8px}.retailer-hero p{color:#e2e8f0;font-size:14px;line-height:1.7;margin:0}.retailer-hero a{display:inline-flex;align-items:center;min-height:40px;padding:10px 16px;margin-top:18px;background:white;border-radius:8px;color:#0f172a;font-size:13px;font-weight:700;text-decoration:none}.retailer-hero a:hover{background:#ecfdf5}
.retailer-products{scroll-margin-top:90px}.retailer-catalog-heading{display:flex;align-items:center;justify-content:space-between;gap:20px;margin-bottom:20px}.retailer-catalog-heading h2{font-size:18px;margin:0;letter-spacing:-.025em}.retailer-catalog-heading p{font-size:13px;color:#8b9ab2;margin:4px 0 0}.retailer-catalog-tools{display:flex;align-items:center;gap:6px}.retailer-search{display:flex;align-items:center;gap:10px;margin:0;background:#fff;border:1px solid #dce4ef;border-radius:9px;padding:0 12px;width:256px;color:#8b9ab2}.retailer-search input{font-family:inherit;font-size:13px;font-weight:400;min-width:0;height:38px;margin:0;padding:0;border:0;border-radius:8px;background:transparent;outline:none}.retailer-search:focus-within{box-shadow:0 0 0 3px #d1fae5;border-color:#34d399}.retailer-product-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px 12px}.retailer-product-card{background:white;border:1px solid #dce3ec;border-radius:13px;overflow:hidden;box-shadow:0 2px 3px #0f172a14;transition:transform .18s,box-shadow .18s}.retailer-product-card:hover{transform:translateY(-3px);box-shadow:0 10px 24px #0f172a12}.retailer-product-photo{height:176px;position:relative;overflow:hidden;background:#e2e8f0}.retailer-product-photo img{width:100%;height:100%;object-fit:cover;transition:transform .4s}.retailer-product-card:hover img{transform:scale(1.04)}.retailer-product-photo>span{position:absolute;left:12px;top:12px;border-radius:6px;background:#fffffff0;padding:5px 8px;font-size:12px;font-weight:700;color:#475569}.retailer-product-photo>small{position:absolute;bottom:8px;right:8px;border-radius:4px;background:#0f172aa3;padding:3px 5px;font-size:10px;color:#fff}.retailer-product-info{padding:16px}.retailer-sku{font-size:12px;font-weight:500;color:#8b9ab2;margin:0 0 6px;overflow-wrap:anywhere}.retailer-product-info h3{margin:0;font-size:14px;line-height:1.5;min-height:42px;font-weight:700;overflow-wrap:anywhere}.retailer-product-bottom{display:flex;align-items:flex-end;justify-content:space-between;gap:8px;margin-top:12px}.retailer-price{color:#047857;font-size:16px;font-weight:800;margin:0 0 4px}.retailer-stock{font-size:12px;color:#8b9ab2;line-height:1.5;margin:0}.retailer-add{display:grid;place-items:center;flex-shrink:0;width:38px;height:38px;min-height:38px;background:#059669;padding:0;border-radius:9px;box-shadow:0 4px 8px #05966925;color:white}.retailer-add:hover:not(:disabled){background:#047857}.retailer-feedback{min-height:250px;display:flex;align-items:center;justify-content:center;flex-direction:column;text-align:center;border:1px solid #e2e8f0;border-radius:12px;background:white;color:#64748b;padding:30px}.retailer-feedback h3{color:#0f172a;font-size:18px;margin:12px 0 4px}.retailer-feedback p{font-size:14px;line-height:1.7;max-width:540px}.retailer-catalog-note{font-size:13px;color:#64748b;line-height:1.8;margin:24px 0 0}.retailer-skeleton{border:1px solid #e2e8f0;border-radius:13px;background:white;overflow:hidden;min-height:320px}.retailer-skeleton div{height:176px;background:#e2e8f0}.retailer-skeleton span{display:block;height:16px;margin:20px 16px;background:#f1f5f9;border-radius:4px}.retailer-skeleton span:last-child{width:50%}
@media(max-width:1100px){.retailer-product-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:760px){.retailer-intro{margin-bottom:20px;flex-direction:column;gap:12px}.retailer-intro h1{font-size:22px}.retailer-source{font-size:12px}.retailer-hero{padding:28px 24px;min-height:252px}.retailer-hero h2{font-size:26px}.retailer-hero p{font-size:14px}.retailer-catalog-heading{align-items:flex-start;flex-direction:column;gap:14px}.retailer-catalog-tools{width:100%}.retailer-search{width:100%}.retailer-product-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.retailer-product-photo{height:140px}.retailer-product-info{padding:12px}.retailer-product-bottom{align-items:flex-start;flex-wrap:wrap}.retailer-price{font-size:14px}.retailer-product-photo>span{left:8px;top:8px;font-size:11px}.retailer-product-info h3{font-size:14px;min-height:42px}}
@media(prefers-reduced-motion:reduce){.retailer-product-card,.retailer-product-photo img{transition:none}}
.retailer-product-select{display:block;width:100%;min-height:0;padding:0;border:0;border-radius:0;background:transparent;color:inherit;font:inherit;text-align:left}.retailer-product-select:disabled{opacity:1;cursor:not-allowed}.retailer-product-select:disabled .retailer-add{opacity:.45}.retailer-product-select:focus-visible{outline-offset:-3px}.retailer-availability{color:#047857;font-size:16px;font-weight:800;margin:0 0 4px}.retailer-add{display:inline-flex;width:auto;height:auto;align-items:center;gap:6px;min-height:36px;padding:8px 10px;font-size:12px}
</style>
