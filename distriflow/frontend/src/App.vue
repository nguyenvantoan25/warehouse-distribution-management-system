<script setup lang="ts">
import { RouterView, useRoute, useRouter } from 'vue-router'
import { watch, onUnmounted } from 'vue'
import { auth, expireSession } from './app/access'
import { clearNotices } from './shared/feedback/notifications'
import NotificationHost from './shared/components/NotificationHost.vue'
import ConfirmDialog from './shared/components/ConfirmDialog.vue'
import { finishConfirmation } from './shared/feedback/confirm'
import { startRealtime, stopRealtime } from './shared/realtime/client'
import LiveSyncStatus from './shared/components/LiveSyncStatus.vue'
const router = useRouter()
watch(() => auth.user?.id, id => {
  stopRealtime()
  if (id) startRealtime(() => { expireSession(); void router.replace('/login') })
}, { immediate: true })
onUnmounted(stopRealtime)
watch(() => auth.user?.id, () => { clearNotices(); finishConfirmation(false) }, { flush: 'sync' })
const route = useRoute()
watch(() => route.fullPath, () => finishConfirmation(false))
</script>
<template><RouterView /><LiveSyncStatus/><NotificationHost/><ConfirmDialog/></template>
