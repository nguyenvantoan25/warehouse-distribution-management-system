<script setup lang="ts">
import { ArrowUpRight, Warehouse } from 'lucide-vue-next'
import PartnerShell from '../../shared/layouts/PartnerShell.vue'
const navigation = [
  { to: '/retailer/outbounds', label: 'Yêu cầu xuất kho', permission: 'outbound.read', icon: ArrowUpRight },
  { to: '/retailer/inventory', label: 'Sản phẩm từ kho', permission: 'inventory.read', icon: Warehouse },
]
</script>
<template>
  <PartnerShell title="Cổng đại lý bán lẻ" role-label="Đại lý nhận hàng" :navigation="navigation"/>
</template>
