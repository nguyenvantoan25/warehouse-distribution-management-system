<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Bell } from 'lucide-vue-next'
import { notifications } from '../feedback/notifications'
withDefaults(defineProps<{ links?: { code: string; to: string; label: string }[] }>(), { links: () => [] })
const emit = defineEmits<{ opened: [] }>()
const root = ref<HTMLElement | null>(null)
const open = ref(false)
const unread = computed(() => notifications.filter(n => !n.read).length)
function toggle() { open.value = !open.value; if (open.value) { notifications.forEach(n => { n.read = true }); emit('opened') } }
function outside(event: PointerEvent) { if (!root.value?.contains(event.target as Node)) open.value = false }
onMounted(() => document.addEventListener('pointerdown', outside))
onUnmounted(() => document.removeEventListener('pointerdown', outside))
</script>
<template><div ref="root" class="df-notification-bell" @keydown.esc="open = false"><button type="button" class="df-bell-button" aria-label="Thông báo thao tác" :aria-expanded="open" @click="toggle"><Bell :size="20"/><span v-if="unread || links.length">{{ unread + links.length }}</span></button><section v-if="open" class="df-notification-panel" aria-label="Lịch sử thông báo"><header><b>Thông báo</b><button type="button" @click="notifications.forEach(n => { n.read = true })">Đánh dấu đã đọc</button></header><article v-for="link in links" :key="link.to"><RouterLink :to="link.to" @click="open = false"><b>{{ link.code }}</b><small>{{ link.label }}</small></RouterLink></article><p v-if="!notifications.length && !links.length" class="df-no-notices">Chưa có thông báo trong phiên này.</p><article v-for="notice in notifications" :key="notice.id"><span>{{ notice.message }}</span><small>{{ new Date(notice.at).toLocaleTimeString('vi-VN') }}</small></article></section></div></template>
<style scoped>
.df-notification-bell{position:relative;display:inline-flex;flex-shrink:0}.df-bell-button{position:relative;display:grid;place-items:center;min-width:40px;min-height:40px;margin:0;padding:8px;background:transparent;border:0;color:#64748b;box-shadow:none}.df-bell-button>span{position:absolute;top:0;right:0;background:#b42318;color:#fff;border-radius:10px;padding:0 4px;font-size:10px}.df-notification-panel{position:absolute;right:0;top:calc(100% + 10px);width:min(360px,calc(100vw - 32px));max-height:420px;overflow:auto;padding:0;border:1px solid #e2e8f0;border-radius:12px;background:white;color:#334155;box-shadow:0 16px 40px #0f172a25;z-index:100}.df-notification-panel header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px;border-bottom:1px solid #e2e8f0}.df-notification-panel header button{width:auto;min-height:32px;font-size:12px;padding:0;margin:0;background:none;color:#2563eb;box-shadow:none}.df-notification-panel article{padding:14px 16px;border-bottom:1px solid #f1f5f9;font-size:13px;line-height:1.6;overflow-wrap:anywhere}.df-notification-panel small{display:block;color:#94a3b8;margin-top:4px}.df-no-notices{padding:20px;margin:0;font-size:13px}
</style>
<style scoped>
@media(max-width:760px){.df-notification-panel{position:fixed;top:80px;right:16px;width:calc(100vw - 32px);max-height:min(420px,60dvh)}}
</style>
