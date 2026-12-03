<script setup lang="ts">
import { RouterView, useRoute } from 'vue-router'
import { watch } from 'vue'
import { auth } from './app/access'
import { clearNotices } from './shared/feedback/notifications'
import NotificationHost from './shared/components/NotificationHost.vue'
import ConfirmDialog from './shared/components/ConfirmDialog.vue'
import { finishConfirmation } from './shared/feedback/confirm'
watch(() => auth.user?.id, () => { clearNotices(); finishConfirmation(false) }, { flush: 'sync' })
const route = useRoute()
watch(() => route.fullPath, () => finishConfirmation(false))
</script>
<template><RouterView /><NotificationHost/><ConfirmDialog/></template>
