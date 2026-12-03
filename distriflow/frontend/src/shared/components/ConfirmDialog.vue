<script setup lang="ts">
import { ref, watch } from 'vue'
import { confirmation, finishConfirmation } from '../feedback/confirm'
const dialog = ref<HTMLDialogElement | null>(null)
watch(confirmation, value => { if (value) dialog.value?.showModal(); else dialog.value?.close() }, { flush: 'post' })
</script>
<template><dialog ref="dialog" class="df-confirm-dialog" aria-labelledby="df-confirm-title" aria-describedby="df-confirm-message" @cancel.prevent="finishConfirmation(false)"><form @submit.prevent="finishConfirmation(true)"><h2 id="df-confirm-title">{{ confirmation?.title }}</h2><p id="df-confirm-message">{{ confirmation?.message }}</p><footer><button type="button" class="ops-button secondary" autofocus @click="finishConfirmation(false)">Hủy</button><button type="submit" class="ops-button">Xác nhận</button></footer></form></dialog></template>
<style scoped>
.df-confirm-dialog{position:fixed;inset:0;width:min(460px,calc(100vw - 32px));max-height:calc(100dvh - 48px);margin:auto;padding:28px;border:1px solid #e2e8f0;border-radius:16px;box-shadow:0 24px 80px #0f172a40;background:white;color:#172b3a}.df-confirm-dialog::backdrop{background:#0f172a70;backdrop-filter:blur(3px)}.df-confirm-dialog h2{margin:0 0 16px;font-size:20px}.df-confirm-dialog p{font-size:15px;line-height:1.8;margin:0;overflow-wrap:anywhere}.df-confirm-dialog footer{display:flex;justify-content:flex-end;gap:12px;margin-top:24px}.df-confirm-dialog button{width:auto;min-height:44px;margin:0}
</style>
