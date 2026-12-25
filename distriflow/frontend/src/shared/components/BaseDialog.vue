<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { X } from 'lucide-vue-next'
defineOptions({ inheritAttrs: false })
const props = defineProps<{ title: string; busy?: boolean; wide?: boolean }>()
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement | null>(null)
function close() { if (!props.busy) emit('close') }
onMounted(() => dialog.value?.showModal())
onBeforeUnmount(() => dialog.value?.close())
</script>
<template>
  <Teleport to="body">
    <dialog ref="dialog" v-bind="$attrs" class="base-dialog" :class="{ 'base-dialog-wide': wide }" :aria-label="title" aria-modal="true" @cancel.prevent="close">
      <header><h2>{{ title }}</h2><button type="button" class="ops-icon-button" :aria-label="`Đóng ${title}`" :disabled="busy" @click="close"><X :size="20" aria-hidden="true"/></button></header>
      <div class="base-dialog-body"><slot/></div>
    </dialog>
  </Teleport>
</template>
<style scoped>
.base-dialog.base-dialog-wide{width:min(1000px,calc(100vw - 32px))}
.base-dialog{position:fixed;inset:0;margin:auto;width:min(560px,calc(100vw - 32px));max-height:calc(100dvh - 32px);padding:0;border:1px solid #dbe5ec;border-radius:16px;background:#fff;color:#172b3a;box-shadow:0 24px 80px #0f172a40;overflow:auto}.base-dialog::backdrop{background:#0f172a70;backdrop-filter:blur(3px)}.base-dialog header{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:20px 24px;border-bottom:1px solid #e2e8f0}.base-dialog h2{margin:0;font-size:20px;line-height:1.5}.base-dialog header button{flex-shrink:0}.base-dialog-body{padding:24px}.base-dialog :deep(button:focus-visible),.base-dialog :deep(input:focus-visible){outline:3px solid #087f8c;outline-offset:2px}@media(max-width:600px){.base-dialog header{padding:16px}.base-dialog h2{font-size:18px}.base-dialog-body{padding:16px}.base-dialog header button{min-width:44px;min-height:44px}}
</style>
