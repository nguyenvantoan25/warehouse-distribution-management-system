<script setup lang="ts">
import { computed, ref } from 'vue'
import { Camera, Trash2 } from 'lucide-vue-next'
import { auth } from '../../app/access'
import { ApiError } from '../../shared/api/client'
import BaseDialog from '../../shared/components/BaseDialog.vue'
import { confirmAction } from '../../shared/feedback/confirm'
import { prepareAvatar, saveAvatar } from './avatar'

const emit = defineEmits<{ close: [] }>()
const actor = auth.user?.id
const initialUrl = auth.user?.avatarUrl ?? null
const preview = ref<string|null>(initialUrl), pixels = ref<string|null>(null)
const changed = ref(false), busy = ref(false), preparing = ref(false), uncertain = ref(false), error = ref('')
const input = ref<HTMLInputElement|null>(null)
const initials = computed(() => (auth.user?.displayName || auth.user?.username || '').slice(0,2).toUpperCase())
const roles:Record<string,string> = {WAREHOUSE_ADMIN:'Quản trị kho',SUPPLIER:'Nhà cung cấp',RETAILER_OWNER:'Đại lý',SHIPPER:'Shipper'}
async function choose(event:Event) {
  const element = event.target as HTMLInputElement
  const file = element.files?.[0];element.value=''
  if (!file || busy.value || preparing.value || uncertain.value) return
  preparing.value=true;error.value=''
  try { const image=await prepareAvatar(file);preview.value=image.preview;pixels.value=image.pixels;changed.value=true }
  catch(e){error.value=e instanceof Error?e.message:'Không đọc được ảnh. Hãy chọn ảnh khác.'}
  finally {preparing.value=false}
}
function remove() { if(busy.value||preparing.value||uncertain.value)return;preview.value=null;pixels.value=null;changed.value=!!initialUrl;error.value='' }
async function close() {
  if(busy.value||preparing.value)return
  if(changed.value && !await confirmAction(uncertain.value?'Chưa xác minh ảnh đã lưu. Đóng và kiểm tra lại khi mở thông tin tài khoản?':'Bỏ thay đổi ảnh đại diện chưa lưu?'))return
  emit('close')
}
async function save() {
  if(!changed.value||busy.value||preparing.value||auth.user?.id!==actor)return
  busy.value=true;error.value=''
  try {
    const result=await saveAvatar(pixels.value)
    if(auth.user && auth.user.id===actor && result.id===actor)auth.user.avatarUrl=result.avatarUrl
    changed.value=false;uncertain.value=false;emit('close')
  } catch(e) {
    uncertain.value=!(e instanceof ApiError)||e.status>=500
    error.value=uncertain.value?'Chưa xác minh kết quả lưu. Thử lại cùng ảnh để kiểm tra, không chọn ảnh mới.':e instanceof Error?e.message:'Không lưu được ảnh.'
  } finally {busy.value=false}
}
</script>

<template>
  <BaseDialog title="Thông tin tài khoản của tôi" :busy="busy || preparing" @close="close">
    <form class="profile-form" @submit.prevent="save">
      <div class="profile-photo"><img v-if="preview" :src="preview" alt="Ảnh đại diện xem trước"/><span v-else>{{ initials }}</span></div>
      <div class="profile-actions"><button type="button" class="ops-button secondary" :disabled="busy || preparing || uncertain" @click="input?.click()"><Camera :size="17"/> Chọn ảnh</button><button v-if="preview" type="button" class="ops-icon-button" aria-label="Xóa ảnh đại diện" title="Xóa ảnh đại diện" :disabled="busy || preparing || uncertain" @click="remove"><Trash2 :size="18"/></button></div>
      <input ref="input" class="profile-file" type="file" accept="image/png,image/jpeg,image/webp" aria-label="Chọn tệp ảnh đại diện" :disabled="busy || preparing || uncertain" @change="choose"/>
      <p class="profile-hint">PNG, JPG hoặc WebP · tối đa 3 MB. Ảnh được cắt vuông ở giữa.</p>
      <dl><div><dt>Họ tên</dt><dd>{{ auth.user?.displayName || auth.user?.username }}</dd></div><div><dt>Tên tài khoản</dt><dd>{{ auth.user?.username }}</dd></div><div><dt>Vai trò</dt><dd>{{ roles[auth.user?.role ?? ''] || auth.user?.role }}</dd></div></dl>
      <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p><p v-if="preparing" role="status">Đang xử lý ảnh…</p>
      <footer><button type="submit" class="ops-button" :disabled="!changed || busy || preparing">{{ busy ? 'Đang lưu…' : uncertain ? 'Thử lại cùng ảnh' : 'Lưu ảnh đại diện' }}</button></footer>
    </form>
  </BaseDialog>
</template>

<style scoped>
.profile-photo{width:112px;height:112px;margin:0 auto 16px;display:grid;place-items:center;border-radius:50%;overflow:hidden;background:#172b3a;color:#fff;font-size:30px;font-weight:700;border:4px solid #e6f5f5}.profile-photo img{width:100%;height:100%;object-fit:cover}.profile-actions{display:flex;align-items:center;justify-content:center;gap:8px}.profile-actions button{min-height:44px}.profile-actions .ops-icon-button{color:#b42318;min-width:44px}.profile-file{display:none}.profile-hint{font-size:13px;color:#64748b;line-height:1.7;text-align:center;margin:12px 0 24px}.profile-form dl{margin:0;display:grid;gap:16px}.profile-form dl>div{display:grid;grid-template-columns:140px minmax(0,1fr);gap:12px}.profile-form dt{color:#64748b;font-size:14px}.profile-form dd{margin:0;font-size:14px;font-weight:600;overflow-wrap:anywhere}.profile-form footer{display:flex;justify-content:flex-end;border-top:1px solid #e2e8f0;margin-top:24px;padding-top:20px}.profile-form footer button{min-height:44px}@media(max-width:600px){.profile-form dl>div{grid-template-columns:1fr;gap:4px}.profile-form footer button{width:100%}}
</style>
