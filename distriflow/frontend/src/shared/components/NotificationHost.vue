<script setup lang="ts">
import { computed } from 'vue'
import { X, CircleCheck, CircleAlert, Info, TriangleAlert } from 'lucide-vue-next'
import { notifications, dismissNotice } from '../feedback/notifications'
const visible = computed(() => notifications.filter(n => n.visible))
const icons = { success: CircleCheck, error: CircleAlert, warning: TriangleAlert, info: Info }
const labels = { success: 'Đã ghi nhận', error: 'Cần kiểm tra', warning: 'Lưu ý', info: 'Thông báo' }
</script>
<template><div class="df-toast-host" aria-label="Thông báo thao tác"><article v-for="notice in visible" :key="notice.id" class="df-toast" :class="notice.tone" :role="notice.tone === 'error' ? 'alert' : 'status'"><component :is="icons[notice.tone]" :size="22" aria-hidden="true"/><div><b>{{ labels[notice.tone] }}</b><p>{{ notice.message }}</p></div><button type="button" aria-label="Đóng thông báo" @click="dismissNotice(notice.id)"><X :size="18"/></button></article></div></template>
<style scoped>
.df-toast-host{position:fixed;bottom:max(24px,env(safe-area-inset-bottom));right:18px;z-index:10000;display:grid;gap:12px;width:min(410px,calc(100vw - 32px));pointer-events:none}.df-toast{pointer-events:auto;display:flex;align-items:flex-start;gap:12px;padding:16px;background:#fff;border:1px solid #cbd5e1;border-left:4px solid #2563eb;border-radius:12px;box-shadow:0 12px 36px #0f172a25;color:#334155;font-size:14px;line-height:1.6;overflow-wrap:anywhere}.df-toast>svg{flex-shrink:0;margin-top:3px;color:#2563eb}.df-toast>div{flex:1;min-width:0}.df-toast p{margin:3px 0 0;font-size:14px}.df-toast b{font-size:14px}.df-toast button{flex-shrink:0;display:grid;place-items:center;width:32px;min-height:32px;margin:0;padding:0;background:transparent;color:#64748b;box-shadow:none;border:0}.df-toast.error{border-left-color:#b42318}.df-toast.error>svg{color:#b42318}.df-toast.success{border-left-color:#059669}.df-toast.success>svg{color:#059669}.df-toast.warning{border-left-color:#b45309}.df-toast.warning>svg{color:#b45309}
@media(max-width:760px){.df-toast-host{bottom:max(100px,env(safe-area-inset-bottom));right:16px}}
@media(prefers-reduced-motion:no-preference){.df-toast{animation:notice-in .18s ease-out}@keyframes notice-in{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}}
</style>
