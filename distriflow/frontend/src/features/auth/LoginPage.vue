<script setup lang="ts">
import { useNotice } from '../../shared/feedback/notifications'

import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login, homePath } from '../../app/access'
import DistriFlowLogo from '../../shared/components/DistriFlowLogo.vue'
import { ArrowRight } from 'lucide-vue-next'
const username = ref(''); const password = ref(''); const busy = ref(false); const error = useNotice('error')
const router = useRouter()
async function submit() {
  busy.value = true; error.value = ''
  try { await login(username.value, password.value); password.value = ''; await router.replace(homePath()) }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không thể đăng nhập' }
  finally { busy.value = false }
}
</script>
<template><main class="login-shell"><form class="card" @submit.prevent="submit">
  <DistriFlowLogo full/><h1>Chào mừng trở lại</h1>
  <label for="username">Tên đăng nhập</label><input id="username" v-model="username" required autocomplete="username" />
  <label for="password">Mật khẩu</label><input id="password" v-model="password" type="password" required autocomplete="current-password" />
  <p v-if="error" role="alert" class="error">{{ error }}</p>
  <button :disabled="busy" type="submit">{{ busy ? 'Đang đăng nhập…' : 'Đăng nhập' }} <ArrowRight :size="16"/></button>
</form></main></template>
