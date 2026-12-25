<script setup lang="ts">
import { liveState } from '../realtime/client'
</script>
<template><aside v-if="liveState.status !== 'stopped' && (liveState.status !== 'connected' || liveState.pending)" class="df-live-status" role="status" aria-label="Trạng thái đồng bộ">{{ liveState.pending ? 'Có cập nhật mới · giữ nguyên phần đang nhập' : liveState.status === 'paused' ? 'Tạm ngưng đồng bộ · kết nối lại khi mở trang/có mạng' : 'Đang nối lại đồng bộ dữ liệu…' }}</aside></template>
<style scoped>.df-live-status{position:fixed;bottom:12px;left:18px;z-index:90;max-width:calc(100vw - 32px);padding:8px 12px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;color:#475569;font-size:12px;box-shadow:0 2px 12px #0f172a15}@media(max-width:760px){.df-live-status{bottom:76px;left:16px;right:16px;text-align:center}}</style>
