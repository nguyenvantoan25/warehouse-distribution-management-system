<script setup lang="ts">
defineProps<{ status: string }>()
const label: Record<string, string> = { ready_for_handover: 'Sẵn sàng bàn giao', pending_confirmations: 'Chờ đủ xác nhận', handed_over: 'Đã xuất kho · Đang giao', destination_arrived: 'Đã đến đại lý', delivered: 'Đã giao · Chờ đại lý xác nhận', completed: 'Hoàn thành', submitted: 'Chờ duyệt', approved: 'Đã duyệt', received: 'Đã kiểm nhận', stocked: 'Đã nhập kho', rejected: 'Đã từ chối', picked: 'Đã soạn hàng', packed: 'Đã đóng kiện', cancelled: 'Đã hủy' }
</script>
<template><span class="badge" :class="`badge--${status}`">{{ label[status] ?? status }}</span></template>
<style scoped>
.badge--submitted{background:#fffbeb;color:#b45309;border-color:#fef3c7}
.badge--approved,.badge--received,.badge--picked{background:#eff6ff;color:#1d4ed8;border-color:#dbeafe}
.badge--stocked,.badge--packed{background:#ecfdf5;color:#047857;border-color:#d1fae5}
.badge--cancelled,.badge--rejected{background:#fef2f2;color:#b91c1c;border-color:#fee2e2}
.badge.badge--handed_over,.badge.badge--destination_arrived{background:#eff6ff;color:#1d4ed8;border:1px solid #dbeafe}
.badge.badge--delivered{background:#fffbeb;color:#92400e;border:1px solid #fde68a}
.badge.badge--completed{background:#ecfdf5;color:#047857;border:1px solid #a7f3d0}
</style>
