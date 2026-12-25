<script setup lang="ts">
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'

import { useNotice } from '../../shared/feedback/notifications'

import { onMounted, ref } from 'vue'
import { Plus, Trash2, X } from 'lucide-vue-next'
import { getSupplierIntake, submitSupplierIntake, type SupplierProduct } from './api'
const emit = defineEmits<{ saved: [id: string]; close: [] }>()
const products = ref<SupplierProduct[]>([]); const loading = ref(true); const busy = ref(false); const error = useNotice('error')
const lines = ref([{ sku_id: '', quantity: 1 }])
async function load(silent: unknown = false) {
  silent = silent === true; if (!silent) loading.value = true; error.value = ''; try { products.value = (await getSupplierIntake()).products } catch(e) { error.value = e instanceof Error ? e.message : 'Không tải được hàng cung ứng' } finally { loading.value = false } }
async function save() {
  if (busy.value) return
  if (lines.value.some(line => !products.value.some(p => p.id === line.sku_id))) { error.value = 'Chọn mặt hàng đã được admin cấp mã.'; return }
  if (new Set(lines.value.map(line => line.sku_id)).size !== lines.value.length) { error.value = 'Mỗi SKU chỉ xuất hiện một dòng.'; return }
  busy.value = true; error.value = ''
  try { const result = await submitSupplierIntake(lines.value); emit('saved', result.id) }
  catch(e) { error.value = e instanceof Error ? e.message : 'Chưa xác định kết quả gửi; hãy kiểm tra danh sách phiếu trước khi thử lại.' }
  finally { busy.value = false }
}
onMounted(load)
useLiveRefresh(['catalog'], () => load(true), () => loading.value || busy.value)
</script>
<template>
  <div class="module-modal" role="dialog" aria-modal="true" aria-label="Tạo yêu cầu nhập">
    <form class="ops-panel module-editor" @submit.prevent="save">
      <div class="ops-panel-heading"><h2>Tạo yêu cầu nhập kho</h2><button type="button" class="ops-icon-button" aria-label="Đóng" :disabled="busy" @click="emit('close')"><X :size="19"/></button></div>
      <div class="module-editor-body">
        <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p>
        <p v-if="loading" class="ops-loading">Đang tải sản phẩm…</p>
        <template v-else>
          <div class="module-line-head"><h2>Chi tiết hàng hóa</h2><button type="button" class="ops-button secondary" :disabled="busy || !products.length" @click="lines.push({ sku_id: '', quantity: 1 })"><Plus :size="14"/> Thêm dòng</button></div>
          <div v-for="(line,index) in lines" :key="index" class="module-request-line">
            <label>Mã SKU · Tên hàng<select v-model="line.sku_id" required aria-label="SKU" :disabled="busy"><option value="">Chọn mặt hàng</option><option v-for="p in products" :key="p.id" :value="p.id">{{ p.code }} · {{ p.name }}</option></select></label>
            <label>Số lượng (Thùng)<input v-model.number="line.quantity" aria-label="Số lượng" type="number" min="1" max="10000000" step="1" required :disabled="busy"/></label>
            <button type="button" class="ops-icon-button" :aria-label="`Xóa dòng ${index+1}`" :disabled="busy || lines.length === 1" @click="lines.splice(index,1)"><Trash2 :size="16"/></button>
          </div>
          <p v-if="!products.length && !error" class="module-note">Chưa có mặt hàng được cấp. Admin cần khai báo hàng cung ứng cho tài khoản này.</p>
          <button v-if="error || !products.length" type="button" class="ops-button secondary" :disabled="busy" @click="load">Tải lại danh sách hàng</button>
        </template>
      </div>
      <div class="module-editor-footer"><button type="button" class="ops-button secondary" :disabled="busy" @click="emit('close')">Hủy</button><button class="ops-button" :disabled="busy || loading || !products.length">{{ busy ? 'Đang gửi…' : 'Gửi yêu cầu' }}</button></div>
    </form>
  </div>
</template>
