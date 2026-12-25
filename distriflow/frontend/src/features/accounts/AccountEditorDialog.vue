<script setup lang="ts">
import { computed, ref } from 'vue'
import { Eye, EyeOff } from 'lucide-vue-next'
import BaseDialog from '../../shared/components/BaseDialog.vue'
import AccountPasswordViewer from './AccountPasswordViewer.vue'
import { createAccount, updateAccount, type DirectoryAccount, type ManagedRole, type UnlinkedPartner } from './directory-api'
const props = defineProps<{ role: ManagedRole; label: string; account?: DirectoryAccount | null; partners: UnlinkedPartner[] }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const title = computed(() => `${props.account ? 'Sửa' : 'Thêm'} ${props.label.toLowerCase()}`)
const name = ref(props.account?.name ?? '')
const username = ref(props.account?.username ?? '')
const goods = ref(props.account?.suppliedGoods ?? '')
const password = ref(''); const organization = ref(''); const showPassword = ref(false)
const busy = ref(false); const error = ref('')
function selectPartner() {
  const partner = props.partners.find(p => p.id === organization.value)
  if (partner) { name.value = partner.name; goods.value = partner.suppliedGoods ?? '' }
}
async function save() {
  if (busy.value) return
  busy.value = true; error.value = ''
  const input = { username: username.value, name: name.value, supplied_goods: props.role === 'SUPPLIER' ? goods.value : null }
  try {
    if (props.account) await updateAccount(props.account.id, { ...input, version: props.account.version, ...(password.value ? { password: password.value } : {}) })
    else await createAccount({ ...input, role: props.role, password: password.value, organization_id: organization.value || null })
    emit('saved')
  } catch (e) { error.value = e instanceof Error ? e.message : 'Không lưu được tài khoản' }
  finally { password.value = ''; busy.value = false }
}
</script>
<template>
  <BaseDialog :title="title" :busy="busy" @close="emit('close')">
    <form class="module-form account-editor" @submit.prevent="save">
      <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p>
      <fieldset :disabled="busy">
        <label v-if="!account && partners.length">Đối tác đã có, chưa có tài khoản<select v-model="organization" aria-label="Liên kết đối tác hiện có" @change="selectPartner"><option value="">Tạo đối tác mới cùng tài khoản</option><option v-for="p in partners" :key="p.id" :value="p.id">{{ p.name }}</option></select></label>
        <label>Tên<input v-model="name" required minlength="2" maxlength="150" aria-label="Tên" autofocus/></label>
        <label>Tài khoản<input v-model="username" required minlength="3" maxlength="80" pattern="[A-Za-z0-9_.\-]+" autocomplete="off" aria-label="Tài khoản"/></label>
        <AccountPasswordViewer v-if="account" :key="`${account.id}:${account.version}`" :account="account"/>
        <label>{{ account ? 'Mật khẩu mới' : 'Mật khẩu' }}<input v-model="password" :type="showPassword ? 'text' : 'password'" :required="!account" minlength="10" maxlength="128" autocomplete="new-password" :aria-label="account ? 'Mật khẩu mới' : 'Mật khẩu'"/></label>
        <button type="button" class="ops-button secondary" :aria-pressed="showPassword" @click="showPassword = !showPassword"><component :is="showPassword ? EyeOff : Eye" :size="16"/> {{ showPassword ? 'Ẩn mật khẩu đang nhập' : 'Hiện mật khẩu đang nhập' }}</button>
        <p v-if="account" class="module-note">Để trống mật khẩu nếu không đổi. Sau khi sửa, tài khoản cần đăng nhập lại.</p>
        <label v-if="role === 'SUPPLIER'">Loại hàng cung cấp<textarea v-model="goods" required maxlength="1000" rows="3" aria-label="Loại hàng cung cấp"/></label>
      </fieldset>
      <footer><button type="button" class="ops-button secondary" :disabled="busy" @click="emit('close')">{{ account ? 'Hủy sửa' : 'Hủy' }}</button><button class="ops-button" :disabled="busy">{{ busy ? 'Đang lưu…' : 'Lưu tài khoản' }}</button></footer>
    </form>
  </BaseDialog>
</template>
<style scoped>
.account-editor{padding:0}.account-editor fieldset{padding:0;margin:0;border:0;min-width:0}.account-editor label{font-size:14px}.account-editor input{height:44px;font-size:14px}.account-editor textarea{display:block;width:100%;margin-top:6px;border:1px solid #dbe3ed;border-radius:8px;padding:10px;font:inherit;resize:vertical}.account-editor footer{display:flex;justify-content:flex-end;gap:10px;border-top:1px solid #e2e8f0;margin-top:24px;padding-top:20px}.account-editor button{min-height:42px}.account-editor :deep(.account-password-view){margin-bottom:18px}
</style>
