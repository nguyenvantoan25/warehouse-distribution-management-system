<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Bell, RefreshCw, CheckCheck, X } from 'lucide-vue-next'
import { notifications } from '../feedback/notifications'
import { getInbox, readInbox, type InboxItem, type InboxPage } from '../feedback/inbox-api'
import { liveState } from '../realtime/client'
import { useLiveRefresh } from '../realtime/useLiveRefresh'
import PaginationBar from './PaginationBar.vue'
const syncLabel = computed(() => liveState.status === 'connected' ? 'Đồng bộ trực tiếp đang kết nối' : 'Đồng bộ đang tạm ngưng hoặc nối lại')
const router = useRouter()
const root = ref<HTMLElement | null>(null), bell = ref<HTMLButtonElement | null>(null)
const open = ref(false), inbox = ref<InboxPage>({ items: [], total: 0, unread: 0 })
const loading = ref(false), saving = ref(false), loaded = ref(false), error = ref('')
const page = ref(1), size = ref(20)
const unread = computed(() => inbox.value.unread + notifications.filter(n => !n.read).length)
let disposed = false, pending = false
let timer: ReturnType<typeof setInterval>
async function load() {
  if (loading.value) { pending = true; return }
  loading.value = true
  try {
    const result = await getInbox(page.value, size.value)
    if (disposed) return
    inbox.value = result; loaded.value = true; error.value = ''
    if (page.value > Math.max(1, Math.ceil(result.total / size.value))) page.value = 1
  } catch { if (!disposed) error.value = 'Chưa tải được thông báo. Vui lòng thử lại.' }
  finally { loading.value = false; if (pending && !disposed) { pending = false; void load() } }
}
function toggle() { open.value = !open.value; if (open.value) void load() }
function close() { open.value = false; bell.value?.focus() }
function outside(event: PointerEvent) { if (!root.value?.contains(event.target as Node)) open.value = false }
function keydown(event: KeyboardEvent) { if (open.value && event.key === 'Escape') close() }
async function readAll() {
  if (saving.value || !loaded.value) return
  saving.value = true
  try { await readInbox([], true); notifications.forEach(n => { n.read = true }); await load() }
  catch { error.value = 'Chưa lưu được trạng thái đã đọc. Vui lòng thử lại.' }
  finally { saving.value = false }
}
async function activate(item: InboxItem) {
  if (saving.value) return
  saving.value = true
  try {
    if (!item.read) await readInbox([item.id])
    await load()
    const target = router.resolve(item.to)
    await router.push({ path: target.path, query: { ...target.query, notice: item.id } })
    open.value = false
  }
  catch { error.value = 'Chưa mở được thông báo. Hãy tải lại để kiểm tra quyền truy cập.' }
  finally { saving.value = false }
}
watch([page, size], () => { void load() })
useLiveRefresh(['inbound', 'outbound', 'tasks', 'accounts'], load, () => saving.value)
onMounted(() => {
  void load(); document.addEventListener('pointerdown', outside); document.addEventListener('keydown', keydown)
  timer = setInterval(() => { if (!document.hidden) void load() }, 15000)
})
onUnmounted(() => { disposed = true; clearInterval(timer); document.removeEventListener('pointerdown', outside); document.removeEventListener('keydown', keydown) })
</script>
<template>
  <div ref="root" class="df-notification-bell" @keydown.esc.stop="close">
    <button ref="bell" type="button" class="df-bell-button" :title="syncLabel" aria-label="Thông báo thao tác" :aria-expanded="open" @click="toggle"><Bell :size="20"/><span v-if="unread">{{ unread > 99 ? '99+' : unread }}</span><span v-else-if="error">!</span></button>
    <section v-if="open" class="df-notification-panel" aria-label="Lịch sử thông báo" :aria-busy="loading">
      <header><b>Thông báo <small v-if="loaded">{{ unread }} chưa đọc</small></b><button type="button" class="df-close" aria-label="Đóng thông báo" @click="close"><X :size="18"/></button></header>
      <div class="df-notice-actions"><button type="button" :disabled="loading || saving" @click="load"><RefreshCw :size="14"/> Tải lại</button><button type="button" :disabled="!loaded || !unread || saving" @click="readAll"><CheckCheck :size="14"/> Đánh dấu đã đọc</button></div>
      <p class="df-sync-label" role="status">{{ syncLabel }}</p>
      <p v-if="error" class="df-inbox-error" role="alert">{{ error }}<span v-if="loaded"> Đang hiển thị dữ liệu lần trước.</span></p>
      <p v-if="loading && !loaded" class="df-no-notices">Đang tải thông báo…</p>
      <p v-else-if="loaded && !inbox.total && !notifications.length" class="df-no-notices">Chưa có thông báo.</p>
      <article v-for="item in inbox.items" :key="item.id" :class="{ 'df-unread': !item.read }"><button type="button" class="df-inbox-item" :disabled="saving" @click="activate(item)"><b>{{ item.code }}<i v-if="!item.read" aria-label="Chưa đọc"/></b><span>{{ item.message }}</span><time :datetime="item.at">{{ new Date(item.at).toLocaleString('vi-VN') }}</time></button></article>
      <PaginationBar v-if="inbox.total > size" v-model:page="page" v-model:page-size="size" :total="inbox.total" label="thông báo" :disabled="loading || saving"/>
      <details v-if="notifications.length" class="df-local-notices" open><summary>Thao tác trong phiên</summary><article v-for="notice in notifications" :key="notice.id"><span>{{ notice.message }}</span><small>{{ new Date(notice.at).toLocaleTimeString('vi-VN') }}</small></article></details>
    </section>
  </div>
</template>
<style scoped>
.df-notification-bell{position:relative;display:inline-flex;flex-shrink:0}.df-bell-button{position:relative;display:grid;place-items:center;min-width:40px;min-height:40px;margin:0;padding:8px;background:transparent;border:0;color:#64748b;box-shadow:none}.df-bell-button>span{position:absolute;top:0;right:0;background:#b42318;color:#fff;border-radius:10px;padding:0 4px;font-size:10px}.df-notification-panel{position:absolute;right:0;top:calc(100% + 10px);width:min(400px,calc(100vw - 32px));max-height:min(620px,80dvh);overflow:auto;border:1px solid #e2e8f0;border-radius:12px;background:white;color:#334155;box-shadow:0 16px 40px #0f172a25;z-index:100}.df-notification-panel header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px;border-bottom:1px solid #e2e8f0}.df-notification-panel header small{display:inline;margin-left:8px;font-weight:400;font-size:11px}.df-notification-panel button{width:auto;min-height:36px;font:inherit;box-shadow:none}.df-close{display:grid;place-items:center;background:none;color:#64748b;border:0;padding:5px;margin:0}.df-notice-actions{display:flex;justify-content:space-between;gap:8px;padding:8px 12px}.df-notice-actions button{display:flex;align-items:center;gap:6px;padding:5px;background:#f8fafc;color:#2563eb;border:0;font-size:12px;margin:0}.df-sync-label{margin:0;padding:4px 16px 12px;font-size:11px;color:#64748b}.df-inbox-error{font-size:12px;color:#a13035;background:#fff1f2;padding:12px;margin:0}.df-notification-panel article{border-bottom:1px solid #f1f5f9;font-size:13px;line-height:1.6;overflow-wrap:anywhere}.df-inbox-item{display:grid;gap:4px;width:100%!important;background:none;border:0;color:inherit;text-align:left;border-radius:0;padding:14px 16px;margin:0;font-weight:400}.df-inbox-item:hover{background:#f0f9ff}.df-inbox-item b{display:flex;align-items:center;gap:8px;font-size:13px}.df-inbox-item i{width:7px;height:7px;border-radius:50%;background:#2563eb}.df-unread{background:#eff6ff80}.df-inbox-item time,.df-notification-panel small{display:block;color:#64748b;font-size:11px}.df-no-notices{padding:20px;margin:0;font-size:13px}.df-local-notices summary{padding:12px 16px;font-size:12px;color:#64748b;cursor:pointer}.df-local-notices article{padding:12px 16px}.df-notification-panel button:focus-visible{outline:2px solid #2563eb;outline-offset:-2px}.df-notification-panel button:disabled{opacity:.5;cursor:not-allowed}
@media(max-width:760px){.df-notification-panel{position:fixed;top:76px;right:16px;width:calc(100vw - 32px);max-height:min(620px,75dvh)}}
</style>
