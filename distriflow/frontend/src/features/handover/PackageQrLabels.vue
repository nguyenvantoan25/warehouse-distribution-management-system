<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { Printer, X } from 'lucide-vue-next'

const props = withDefaults(defineProps<{ taskCode: string; warehouseName: string; codes: string[]; title?: string; unitLabel?: string; descriptions?: Record<string, string> }>(), { title: 'Tem QR kiện hàng', unitLabel: 'kiện' })
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement | null>(null)
const labels = ref<{ code: string; url: string }[]>([])
const loading = ref(true), error = ref('')
let generation = 0
async function render() {
  const current = ++generation
  loading.value = true; error.value = ''
  try {
    const { default: qr } = await import('qrcode')
    const result = await Promise.all(props.codes.map(async code => ({ code, url: await qr.toDataURL(code, { errorCorrectionLevel: 'M', margin: 4, width: 256 }) })))
    if (current !== generation) return
    labels.value = result
    await nextTick()
    await Promise.all(Array.from(dialog.value?.querySelectorAll('img') ?? []).map(img => img.decode()))
  } catch { if (current === generation) error.value = 'Chưa tạo được tem QR. Hãy thử lại.' }
  finally { if (current === generation) loading.value = false }
}
watch(() => [props.taskCode, ...props.codes].join('\0'), render, { immediate: true })
function print() { if (!loading.value && !error.value && labels.value.length) window.print() }
onMounted(() => { dialog.value?.showModal(); document.body.classList.add('qr-label-printing') })
onUnmounted(() => { generation++; dialog.value?.close(); document.body.classList.remove('qr-label-printing') })
</script>

<template>
  <Teleport to="body">
    <dialog ref="dialog" class="package-label-dialog" aria-labelledby="package-label-title" @cancel.prevent="emit('close')">
      <header class="qr-no-print"><div><h2 id="package-label-title">{{ title }}</h2><p>{{ taskCode }} · {{ codes.length }} {{ unitLabel }}</p></div><button type="button" aria-label="Đóng tem QR" autofocus @click="emit('close')"><X :size="20"/></button></header>
      <p v-if="error" class="qr-label-error qr-no-print" role="alert">{{ error }} <button type="button" @click="render">Thử lại</button></p>
      <p v-if="loading" class="qr-no-print" role="status">Đang tạo tem…</p>
      <div class="qr-label-scroll"><div class="qr-label-grid">
        <article v-for="label in labels" :key="label.code" class="qr-package-label">
          <b>TTH Logistics</b><span>{{ warehouseName }}</span><small v-if="descriptions?.[label.code]">{{ descriptions[label.code] }}</small><img :src="label.url" :alt="`QR ${unitLabel} ${label.code}`" width="256" height="256"/><strong>{{ label.code }}</strong><small>Phiếu {{ taskCode }}</small>
        </article>
      </div></div>
      <footer class="qr-no-print"><button type="button" class="ops-button secondary" @click="emit('close')">Đóng</button><button type="button" class="ops-button" :disabled="loading || !!error || !labels.length" @click="print"><Printer :size="17"/> In tem QR</button></footer>
    </dialog>
  </Teleport>
</template>

<style scoped>
.package-label-dialog{width:min(820px,calc(100vw - 32px));max-height:85dvh;margin:auto;position:fixed;inset:0;overflow:auto;padding:24px;background:#fff;color:#172b3a;border:1px solid #e2e8f0;border-radius:16px;box-shadow:0 24px 80px #0f172a40}.package-label-dialog::backdrop{background:#0f172a70}.package-label-dialog header{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:20px}.package-label-dialog h2{font-size:20px;margin:0}.package-label-dialog p{font-size:13px;color:#64748b}.package-label-dialog header button{display:grid;place-items:center;width:40px;height:40px;background:#f1f5f9;color:#64748b;border:0;border-radius:8px}.qr-label-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.qr-package-label{display:flex;align-items:center;text-align:center;flex-direction:column;padding:18px;border:1px dashed #94a3b8;border-radius:8px;break-inside:avoid;overflow-wrap:anywhere}.qr-package-label b{font-size:16px;color:#123f64}.qr-package-label span,.qr-package-label small{font-size:12px;color:#475569}.qr-package-label img{max-width:100%;height:auto;object-fit:contain;image-rendering:pixelated}.qr-package-label strong{font-size:15px;font-family:monospace;line-height:1.6}.package-label-dialog footer{display:flex;justify-content:flex-end;gap:10px;margin-top:20px}.qr-label-error{padding:12px;background:#fff1f2;color:#9f1239!important}.package-label-dialog button:focus-visible{outline:3px solid #087f8c;outline-offset:3px}@media(max-width:600px){.package-label-dialog{padding:16px}.qr-label-grid{grid-template-columns:1fr}}
</style>
<style scoped>
.package-label-dialog[open]{display:flex;flex-direction:column}.package-label-dialog header,.package-label-dialog footer{flex-shrink:0}.qr-label-scroll{overflow:auto;min-height:0;flex:1}
</style>
<style>
@media print {
  body.qr-label-printing > :not(.package-label-dialog){display:none!important}
  body.qr-label-printing .package-label-dialog[open]{position:static!important;display:block!important;inset:auto!important;width:100%!important;max-width:none!important;max-height:none!important;overflow:visible!important;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;box-shadow:none!important}
  body.qr-label-printing .qr-no-print,body.qr-label-printing .package-label-dialog::backdrop{display:none!important}
  body.qr-label-printing .qr-label-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6mm}
  body.qr-label-printing .qr-label-scroll{display:block;overflow:visible;min-height:auto}
  body.qr-label-printing .qr-package-label{border:1px dashed #777;border-radius:0;padding:4mm;break-inside:avoid;page-break-inside:avoid}
  body.qr-label-printing .qr-package-label img{width:42mm;height:42mm}
}
</style>
