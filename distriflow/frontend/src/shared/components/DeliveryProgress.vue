<script setup lang="ts">
import type { DeliveryProgress } from '../types/delivery'
defineProps<{ delivery?: DeliveryProgress | null; status: string }>()
const date = (value: string) => new Date(value).toLocaleString('vi-VN')
</script>
<template>
  <section class="delivery-progress" aria-label="Tiến độ giao hàng">
    <h3>Giao hàng đến đại lý</h3>
    <p v-if="['handed_over','destination_arrived','delivered'].includes(status)">Đã xuất kho và trừ tồn. Đơn chưa hoàn thành cho đến khi đại lý xác nhận nhận hàng.</p>
    <ol>
      <li :class="{ done: delivery?.arrivedAt }"><b>Shipper đến đại lý</b><time v-if="delivery?.arrivedAt" :datetime="delivery.arrivedAt">{{ date(delivery.arrivedAt) }}</time><span v-else>Chưa xác nhận</span></li>
      <li :class="{ done: delivery?.deliveredAt }"><b>Shipper xác nhận đã giao</b><time v-if="delivery?.deliveredAt" :datetime="delivery.deliveredAt">{{ date(delivery.deliveredAt) }}</time><span v-else>Chưa xác nhận</span></li>
      <li :class="{ done: delivery?.receivedAt }"><b>Đại lý xác nhận nhận hàng</b><time v-if="delivery?.receivedAt" :datetime="delivery.receivedAt">{{ date(delivery.receivedAt) }}</time><span v-else>Chưa xác nhận</span></li>
    </ol>
  </section>
</template>
<style scoped>
.delivery-progress{margin:20px 0;padding:18px;border:1px solid #e2e8f0;border-radius:12px;background:#f8fafc}.delivery-progress h3{margin:0 0 10px;font-size:16px}.delivery-progress p{font-size:14px;line-height:1.6;color:#475569}.delivery-progress ol{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;padding:0;list-style:none}.delivery-progress li{display:flex;flex-direction:column;gap:6px;border-top:3px solid #cbd5e1;padding-top:10px;font-size:13px}.delivery-progress li.done{border-color:#059669}.delivery-progress time,.delivery-progress span{font-size:12px;color:#64748b}@media(max-width:640px){.delivery-progress ol{grid-template-columns:1fr}}
</style>
