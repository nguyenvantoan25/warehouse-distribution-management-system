<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { Eye, EyeOff } from 'lucide-vue-next'
import BaseDialog from '../../shared/components/BaseDialog.vue'
import { api } from '../../shared/api/client'
import type { DirectoryAccount } from './directory-api'

const props = defineProps<{ account: DirectoryAccount }>()
const dialog = ref(false)
const adminPassword = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
let expiry: ReturnType<typeof setTimeout> | undefined
let generation = 0
function clear() {
  generation += 1
  password.value = ''; adminPassword.value = ''; dialog.value = false; error.value = ''
  if (expiry) clearTimeout(expiry)
}
function concealOnHidden() { if (document.hidden) clear() }
async function reveal() {
  if (busy.value || !adminPassword.value) return
  const requestGeneration = generation
  busy.value = true
  try {
    // This response must never go through command receipts, localStorage or notifications.
    const result = await api<{ password: string }>(`/directory/${props.account.id}/password/reveal`, {
      method: 'POST', cache: 'no-store', body: JSON.stringify({ version: props.account.version, admin_password: adminPassword.value }),
    })
    if (generation !== requestGeneration) return
    password.value = result.password; dialog.value = false
    expiry = setTimeout(clear, 30000)
  } catch (e) { if (generation === requestGeneration) error.value = e instanceof Error ? e.message : 'Không xem được mật khẩu' }
  finally { adminPassword.value = ''; busy.value = false }
}
watch(() => [props.account.id, props.account.version], clear)
window.addEventListener('blur', clear)
document.addEventListener('visibilitychange', concealOnHidden)
onBeforeUnmount(() => { clear(); window.removeEventListener('blur', clear); document.removeEventListener('visibilitychange', concealOnHidden) })
</script>
<template>
  <section class="account-password-view" aria-label="Xem mật khẩu tài khoản">
    <template v-if="password">
      <label>Mật khẩu hiện tại<input :value="password" type="text" readonly autocomplete="off" aria-label="Mật khẩu hiện tại" spellcheck="false"/></label>
      <button type="button" class="ops-button secondary" @click="clear"><EyeOff :size="16"/> Ẩn mật khẩu</button>
      <p class="module-note">Tự ẩn sau 30 giây hoặc khi rời cửa sổ.</p>
    </template>
    <template v-else>
      <button type="button" class="ops-button secondary" :disabled="!account.passwordViewAvailable || busy" @click="dialog = true"><Eye :size="16"/> Xem mật khẩu hiện tại</button>
      <p v-if="!account.passwordViewAvailable" class="module-note">Chưa có bản mật khẩu để xem. Đặt mật khẩu mới và lưu một lần để sử dụng chức năng này.</p>
    </template>
    <BaseDialog v-if="dialog" title="Xác thực để xem mật khẩu" :busy="busy" @close="clear">
        <form class="password-reauth" @submit.prevent="reveal">
          <div class="module-form">
            <p>Xem mật khẩu của <b>{{ account.username }}</b>. Thao tác được ghi vào nhật ký quản trị.</p>
            <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p>
            <label>Mật khẩu quản trị viên<input v-model="adminPassword" type="password" autocomplete="current-password" required maxlength="128" aria-label="Mật khẩu quản trị viên" :disabled="busy" autofocus/></label>
          </div>
          <div class="module-editor-footer"><button type="button" class="ops-button secondary" :disabled="busy" @click="clear">Hủy</button><button class="ops-button" :disabled="busy || !adminPassword">{{ busy ? 'Đang xác thực…' : 'Xác thực và xem' }}</button></div>
        </form>
    </BaseDialog>
  </section>
</template>
<style scoped>
.account-password-view{padding:14px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px}.account-password-view>button{margin-top:6px}.account-password-view input{width:100%;font:inherit}.password-reauth p{font-size:14px;line-height:1.7}.password-reauth .module-form{padding:0}.password-reauth label{font-size:14px}.password-reauth input{font-size:14px;height:44px}.password-reauth .module-editor-footer{padding:16px 0 0}
</style>
