<script setup lang="ts">
import { useNotice } from '../../shared/feedback/notifications'

import { computed, onMounted, ref } from 'vue'
import { FilePlus2, X } from 'lucide-vue-next'
import type { RetailerProduct } from './api'
import { useOutboundDraft } from './outboundDraft'

const props = defineProps<{ product: RetailerProduct }>()
const emit = defineEmits<{ close: []; added: [quantity: number] }>()
const draft = useOutboundDraft()
const dialog = ref<HTMLDialogElement>()
const quantity = ref(1)
const error = useNotice('error')
const alreadySelected = computed(() => draft.lines.find(line => line.id === props.product.id)?.quantity ?? 0)
const remaining = computed(() => Math.max(0, props.product.available - alreadySelected.value))
const valid = computed(() => Number.isInteger(quantity.value) && quantity.value > 0 && quantity.value <= remaining.value)
onMounted(() => dialog.value?.showModal())
function add() {
  if (!valid.value) { error.value = 'Nhập số Thùng nguyên dương, không vượt lượng còn có thể thêm.'; return }
  try { draft.add(props.product, quantity.value); emit('added', quantity.value) }
  catch (e) { error.value = e instanceof Error ? e.message : 'Chưa thêm được vào phiếu xuất.' }
}
</script>
<template>
  <dialog ref="dialog" class="product-outbound-dialog" aria-labelledby="product-outbound-title" @cancel.prevent="emit('close')" @click="event => { if (event.target === dialog) emit('close') }">
    <form @submit.prevent="add">
      <header><div><p>SOẠN PHIẾU XUẤT</p><h2 id="product-outbound-title">Thêm hàng vào phiếu xuất</h2></div><button type="button" class="retailer-icon" aria-label="Đóng chọn số lượng" @click="emit('close')"><X :size="20"/></button></header>
      <p class="product-outbound-code">{{ product.code }}</p><h3>{{ product.name }}</h3>
      <dl><div><dt>Đơn vị tính</dt><dd>{{ product.unit }}</dd></div><div><dt>Khả dụng tại kho</dt><dd>{{ product.available.toLocaleString('vi-VN') }} {{ product.unit }}</dd></div><div><dt>Đã có trong phiếu</dt><dd>{{ alreadySelected }} {{ product.unit }}</dd></div></dl>
      <label>Số lượng thêm ({{ product.unit }})<input v-model.number="quantity" type="number" min="1" :max="remaining" step="1" required autofocus aria-label="Số lượng thêm vào phiếu"/></label>
      <p class="product-outbound-hint">Có thể thêm tối đa {{ remaining.toLocaleString('vi-VN') }} {{ product.unit }} theo khả dụng đang hiển thị. Kho sẽ kiểm tra lại khi gửi và khi duyệt.</p>
      <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p>
      <footer><button type="button" class="ops-button secondary" @click="emit('close')">Hủy</button><button class="ops-button" :disabled="!valid || draft.locked"><FilePlus2 :size="17"/> Thêm vào phiếu xuất</button></footer>
    </form>
  </dialog>
</template>
<style scoped>
.product-outbound-dialog{position:fixed;inset:0;margin:auto;width:min(520px,calc(100% - 32px));max-height:calc(100dvh - 32px);overflow:auto;border:1px solid #e2e8f0;border-radius:16px;padding:28px;background:white;color:#0f172a;font-family:'Be Vietnam Pro',sans-serif;box-shadow:0 24px 80px #0f172a35}.product-outbound-dialog::backdrop{background:#0f172a70;backdrop-filter:blur(3px)}.product-outbound-dialog header{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}.product-outbound-dialog header p{font-size:12px;font-weight:700;letter-spacing:.1em;color:#047857;margin:0 0 8px}.product-outbound-dialog h2{margin:0;font-size:20px;line-height:1.5}.product-outbound-code{font-size:13px;color:#64748b;margin:24px 0 6px}.product-outbound-dialog h3{font-size:17px;line-height:1.7;margin:0 0 20px}.product-outbound-dialog dl{border:1px solid #e2e8f0;border-radius:10px;padding:4px 16px;background:#f8fafc;font-size:14px}.product-outbound-dialog dl>div{display:flex;justify-content:space-between;gap:16px;padding:10px 0}.product-outbound-dialog dt{color:#64748b}.product-outbound-dialog dd{margin:0;font-weight:600}.product-outbound-dialog label{font-size:14px;color:#475569;margin:20px 0 0}.product-outbound-dialog input{font:inherit;font-size:16px;height:46px}.product-outbound-hint{font-size:13px;line-height:1.8;color:#64748b}.product-outbound-dialog footer{display:flex;justify-content:flex-end;flex-wrap:wrap;gap:10px;margin-top:24px}.product-outbound-dialog .ops-button:not(.secondary){background:#059669}
@media(max-width:480px){.product-outbound-dialog{padding:20px}.product-outbound-dialog h2{font-size:18px}.product-outbound-dialog dl>div{gap:8px}}
</style>
