<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { Camera, CameraOff, ScanLine } from 'lucide-vue-next'
import { cameraError } from './scan-rules'

const props = defineProps<{ disabled?: boolean }>()
const emit = defineEmits<{ detected: [code: string] }>()
const video = ref<HTMLVideoElement | null>(null)
const starting = ref(false), running = ref(false), error = ref(''), hint = ref('')
let stream: MediaStream | undefined, timer: ReturnType<typeof setTimeout> | undefined, generation = 0
function stop() {
  generation++; clearTimeout(timer)
  stream?.getTracks().forEach(track => track.stop()); stream = undefined
  if (video.value) { video.value.pause(); video.value.srcObject = null }
  starting.value = false; running.value = false
}
async function start() {
  if (props.disabled || starting.value || running.value) return
  error.value = ''; hint.value = ''
  if (!window.isSecureContext) { error.value = 'Camera cần HTTPS hoặc localhost. Nếu truy cập qua địa chỉ IP bằng HTTP, hãy nhập mã thủ công.'; return }
  if (!navigator.mediaDevices?.getUserMedia) { error.value = 'Trình duyệt không hỗ trợ camera. Hãy nhập mã thủ công.'; return }
  const current = ++generation
  starting.value = true
  try {
    const acquired = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } } })
    if (current !== generation) { acquired.getTracks().forEach(track => track.stop()); return }
    stream = acquired
    acquired.getVideoTracks().forEach(track => track.addEventListener('ended', () => {
      if (current === generation) { stop(); error.value = 'Camera đã ngắt kết nối. Hãy mở lại hoặc nhập mã thủ công.' }
    }, { once: true }))
    const { default: decode } = await import('jsqr')
    if (current !== generation || !video.value) return
    video.value.srcObject = acquired
    await video.value.play()
    if (current !== generation) return
    starting.value = false; running.value = true
    const canvas = document.createElement('canvas')
    const context = canvas.getContext('2d', { willReadFrequently: true })
    if (!context) throw new Error('Canvas unavailable')
    function frame() {
      if (current !== generation || !video.value || props.disabled) return
      try {
        const source = video.value
        if (source.readyState >= 2 && source.videoWidth && source.videoHeight) {
          const scale = Math.min(1, 720 / Math.max(source.videoWidth, source.videoHeight))
          canvas.width = Math.max(1, Math.round(source.videoWidth * scale)); canvas.height = Math.max(1, Math.round(source.videoHeight * scale))
          context!.drawImage(source, 0, 0, canvas.width, canvas.height)
          const pixels = context!.getImageData(0, 0, canvas.width, canvas.height)
          const found = decode(pixels.data, pixels.width, pixels.height, { inversionAttempts: 'attemptBoth' })
          if (found?.data) {
            const code = found.data
            stop(); hint.value = 'Đã đọc QR. Kiểm tra kết quả đối chiếu bên dưới.'
            emit('detected', code)
            return
          }
        }
        timer = setTimeout(frame, 220)
      } catch { stop(); error.value = 'Không đọc được hình camera. Hãy thử lại hoặc nhập mã thủ công.' }
    }
    frame()
  } catch (e) { if (current === generation) { stop(); error.value = cameraError(e) } }
}
function suspend() { if (running.value || starting.value) { stop(); hint.value = 'Camera đã dừng. Bấm mở camera để tiếp tục.' } }
function visibility() { if (document.hidden) suspend() }
watch(() => props.disabled, disabled => { if (disabled) stop() })
onMounted(() => { document.addEventListener('visibilitychange', visibility); window.addEventListener('pagehide', suspend); window.addEventListener('offline', suspend) })
onUnmounted(() => { stop(); document.removeEventListener('visibilitychange', visibility); window.removeEventListener('pagehide', suspend); window.removeEventListener('offline', suspend) })
</script>

<template>
  <section class="qr-camera" aria-label="Quét QR bằng camera">
    <div class="qr-viewport" :class="{ 'is-running': running }">
      <video ref="video" v-show="running || starting" autoplay muted playsinline aria-label="Hình ảnh camera quét QR"/>
      <div v-if="!running && !starting" class="qr-placeholder"><ScanLine :size="42"/><b>Quét mã QR trên kiện</b><span>Ưu tiên camera sau</span></div>
      <div v-if="running" class="qr-guide" aria-hidden="true"/>
      <span v-if="starting" class="qr-starting" role="status">Đang mở camera… Cho phép truy cập khi được hỏi.</span>
      <span v-if="running" class="qr-live"><i/> Đưa QR vào khung hình</span>
    </div>
    <button v-if="running || starting" type="button" class="qr-stop" @click="stop"><CameraOff :size="18"/> Dừng camera</button>
    <button v-else type="button" class="qr-start" :disabled="disabled" @click="start"><Camera :size="19"/> Mở camera quét QR</button>
    <p v-if="error" class="qr-camera-error" role="alert">{{ error }}</p>
    <p v-else-if="hint" class="qr-camera-hint" role="status">{{ hint }}</p>
  </section>
</template>

<style scoped>
.qr-camera{margin:18px 0}.qr-viewport{position:relative;aspect-ratio:4/3;overflow:hidden;isolation:isolate;border-radius:16px;background:#102638;border:1px solid #244359}.qr-viewport video{width:100%;height:100%;object-fit:cover;display:block}.qr-placeholder{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;color:#e3edf5;background:radial-gradient(ellipse at center,#254c64,transparent 70%)}.qr-placeholder svg{color:#56d6c1}.qr-placeholder b{font-size:16px}.qr-placeholder span{font-size:12px;color:#a0b8c9}.qr-guide{position:absolute;inset:17% 20%;border:3px solid #4fe2b5;border-radius:16px;box-shadow:0 0 0 150px #071b2b40;pointer-events:none}.qr-live{position:absolute;bottom:12px;left:50%;transform:translateX(-50%);padding:7px 12px;display:flex;align-items:center;gap:7px;white-space:nowrap;color:white;background:#102638db;border-radius:20px;font-size:12px}.qr-live i{width:7px;height:7px;border-radius:50%;background:#4fe2b5}.qr-starting{position:absolute;inset:auto 12px 12px;background:#102638e6;color:white;padding:12px;border-radius:8px;font-size:13px;text-align:center}.qr-camera button{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;min-height:48px;margin:12px 0 0;font:inherit;border-radius:10px}.qr-camera .qr-stop{background:#f1f5f9;color:#334155;border:1px solid #d5dfeb}.qr-camera-error{font-size:13px;line-height:1.6;background:#fff1f2;border:1px solid #fecdd3;border-radius:8px;padding:12px;color:#9f1239}.qr-camera-hint{font-size:12px;line-height:1.6;color:#64748b}.qr-camera button:focus-visible{outline:3px solid #087f8c;outline-offset:3px}
</style>
