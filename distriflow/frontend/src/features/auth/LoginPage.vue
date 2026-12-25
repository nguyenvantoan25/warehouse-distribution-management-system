<script setup lang="ts">
import { useNotice } from '../../shared/feedback/notifications'

import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login, homePath } from '../../app/access'
import DistriFlowLogo from '../../shared/components/DistriFlowLogo.vue'
import { ArrowRight, Boxes, Eye, EyeOff, LockKeyhole, Truck, UserRound, Warehouse } from 'lucide-vue-next'
const username = ref(''); const password = ref(''); const busy = ref(false); const error = useNotice('error')
const showPassword = ref(false)
const router = useRouter()
async function submit() {
  if (busy.value) return
  busy.value = true; error.value = ''
  try { await login(username.value, password.value); password.value = ''; await router.replace(homePath()) }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không thể đăng nhập' }
  finally { busy.value = false }
}
</script>
<template>
  <main class="login-shell">
    <div class="login-stage">
      <section class="login-story" aria-labelledby="login-story-title">
        <div class="login-wordmark"><span class="login-brand-line"/> TTH LOGISTICS</div>
        <div class="login-story-copy">
          <span class="login-eyebrow">KHO VẬN & PHÂN PHỐI</span>
          <h2 id="login-story-title">Vận hành kho.<br/><span>Kết nối giao nhận.</span></h2>
        </div>
        <div class="login-workflow" aria-label="Quy trình kho vận">
          <span><Warehouse :size="20" aria-hidden="true"/> Nhập kho</span>
          <i aria-hidden="true"/>
          <span><Boxes :size="20" aria-hidden="true"/> Lưu trữ</span>
          <i aria-hidden="true"/>
          <span><Truck :size="20" aria-hidden="true"/> Giao nhận</span>
        </div>
      </section>
      <div class="login-form-column">
        <form class="card login-card" aria-labelledby="login-title" :aria-busy="busy" @submit.prevent="submit">
          <DistriFlowLogo full/>
          <div class="login-card-heading"><span class="login-eyebrow">KHÔNG GIAN LÀM VIỆC</span><h1 id="login-title">Chào mừng trở lại</h1></div>
          <label for="username">Tên đăng nhập</label>
          <div class="login-field"><UserRound :size="18" aria-hidden="true"/><input id="username" v-model="username" required autocomplete="username" autocapitalize="none" :spellcheck="false" :disabled="busy" placeholder="Nhập tên đăng nhập"/></div>
          <label for="password">Mật khẩu</label>
          <div class="login-field login-password-field"><LockKeyhole :size="18" aria-hidden="true"/><input id="password" v-model="password" :type="showPassword ? 'text' : 'password'" required autocomplete="current-password" :disabled="busy" placeholder="Nhập mật khẩu"/><button type="button" class="login-password-toggle" :disabled="busy" :aria-label="showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'" :aria-pressed="showPassword" @click="showPassword = !showPassword"><component :is="showPassword ? EyeOff : Eye" :size="18" aria-hidden="true"/></button></div>
          <p v-if="error" role="alert" class="error">{{ error }}</p>
          <button class="login-submit" :disabled="busy" type="submit"><span>{{ busy ? 'Đang đăng nhập…' : 'Đăng nhập' }}</span><ArrowRight :size="18" aria-hidden="true"/></button>
        </form>
        <p class="login-footer">TTH Logistics <span aria-hidden="true">/</span> Hệ thống quản lý kho & giao nhận</p>
      </div>
    </div>
  </main>
</template>
<style scoped>
.login-shell{position:relative;isolation:isolate;min-height:100vh;min-height:100svh;padding:64px 48px;display:grid;place-items:center;background:#102235 url('/retailer/warehouse.jpg') center/cover no-repeat;font-family:'Be Vietnam Pro',sans-serif}
.login-shell::before{content:'';position:absolute;z-index:-1;inset:0;background:radial-gradient(ellipse at 10% 0,#f6a85d18,transparent 45%),radial-gradient(ellipse at 80% 100%,#1dbbb54a,transparent 55%),linear-gradient(100deg,rgba(9,30,45,.96),rgba(9,37,49,.84) 43%,rgba(9,37,49,.52))}
.login-shell::after{content:'';position:absolute;inset:0;z-index:-1;pointer-events:none;background-image:radial-gradient(#d0edf235 .7px,transparent .7px);background-size:24px 24px;mask-image:linear-gradient(100deg,#000,transparent 65%)}
.login-stage{display:grid;grid-template-columns:minmax(0,1fr) 432px;align-items:center;gap:clamp(48px,7vw,112px);width:100%;max-width:1180px;min-width:0}
.login-story{display:flex;flex-direction:column;align-self:stretch;justify-content:space-between;gap:64px;padding:28px 0;color:#fff;min-width:0}
.login-wordmark{display:flex;align-items:center;gap:14px;font-size:15px;letter-spacing:.16em;font-weight:700;color:#f8fafc}.login-brand-line{height:3px;width:32px;background:#f9a347;border-radius:2px}
.login-eyebrow{font-size:11px;letter-spacing:.16em;font-weight:600}.login-story .login-eyebrow{color:#fdba74}
.login-story h2{font-size:clamp(36px,4vw,58px);line-height:1.2;letter-spacing:-.055em;font-weight:700;margin:20px 0 24px;color:#fff}.login-story h2 span{color:#cbdde9}
.login-story-copy p{max-width:380px;font-size:15px;line-height:1.9;color:#c2cfdb;margin:0}
.login-workflow{display:flex;align-items:center;gap:18px;color:#e2e8f0}.login-workflow span{display:flex;align-items:center;gap:9px;white-space:nowrap;font-size:12px}.login-workflow svg{color:#9db4c5}.login-workflow i{height:1px;flex:1;max-width:36px;background:#ffffff30}
.login-form-column{min-width:0}.login-shell .login-card{max-width:none;padding:32px 36px 28px;border-radius:20px;border:1px solid #ffffffb3;background:#fff;box-shadow:0 24px 80px #020a1859}
.login-card :deep(.tth-brand-full){margin:0 0 24px}.login-card :deep(.tth-logo-full){width:124px;border-radius:12px}
.login-card-heading{text-align:center;margin-bottom:28px}.login-card-heading .login-eyebrow{color:#64748b;font-size:10px}.login-shell h1{font-size:25px;letter-spacing:-.045em;line-height:1.4;margin:8px 0 0;font-weight:700;color:#172b3a}
.login-shell label{font-size:13px;font-weight:600;color:#334155;margin-top:20px}.login-field{position:relative;margin-top:8px}.login-field>svg{position:absolute;left:15px;top:17px;color:#7b8b9c;pointer-events:none}
.login-shell input{font:400 14px 'Be Vietnam Pro',sans-serif;height:52px;margin:0;padding:0 16px 0 44px;border:1px solid #dbe3eb;border-radius:10px;background:#fafcfe;color:#172b3a;outline:none;transition:border-color .15s,box-shadow .15s}.login-shell input::placeholder{color:#94a3b8;font-size:13px}.login-shell input:focus{background:#fff;border-color:var(--primary);box-shadow:0 0 0 3px #087f8c18}.login-password-field input{padding-right:48px}
.login-shell .login-password-toggle{position:absolute;right:4px;top:4px;display:grid;place-items:center;width:44px;height:44px;min-height:44px;margin:0;padding:0;background:transparent;border-radius:7px;color:#64748b;box-shadow:none}.login-password-toggle:hover{color:#087f8c;background:#edf7f8}
.login-shell .login-submit{display:flex;align-items:center;justify-content:space-between;width:100%;height:52px;margin-top:28px;padding:0 18px;background:var(--primary);color:#fff;border-radius:10px;font:600 14px 'Be Vietnam Pro',sans-serif;box-shadow:0 4px 12px #087f8c20;transition:background .15s}.login-submit:hover:not(:disabled){background:#076b76}
.login-shell .error{font-size:13px;line-height:1.6;padding:12px 14px;background:#fef2f2;border:1px solid #fee2e2;border-radius:8px;color:#b42318;margin:16px 0 0}
.login-shell .login-access-note{display:flex;align-items:center;justify-content:center;gap:7px;margin:24px 0 0;font-size:11px;line-height:1.7;color:#64748b}.login-access-note svg{flex-shrink:0}
.login-footer{display:flex;justify-content:center;flex-wrap:wrap;gap:8px;margin:20px 0 0;font-size:10px;line-height:1.8;color:#c2cfdb;text-align:center}.login-footer span{color:#8799ac}
@media(min-width:1700px){.login-stage{max-width:1280px}.login-story h2{font-size:64px}}
@media(max-width:1100px){.login-shell{padding:48px 32px}.login-stage{grid-template-columns:minmax(0,1fr) 400px;gap:40px}.login-story h2{font-size:40px}.login-workflow{gap:10px}.login-workflow span{font-size:11px;gap:6px}.login-workflow i{max-width:20px}}
@media(max-width:800px){.login-shell{padding:36px 20px;background-position:42% center}.login-stage{grid-template-columns:minmax(0,432px);justify-content:center;gap:28px}.login-story{padding:0;gap:20px}.login-wordmark{justify-content:center;font-size:12px}.login-story-copy,.login-workflow{display:none}.login-shell::before{background:linear-gradient(160deg,rgba(8,24,42,.88),rgba(8,24,42,.68))}.login-footer{font-size:10px}}
@media(max-width:420px){.login-shell{padding:28px 16px}.login-shell .login-card{padding:26px 24px 24px;border-radius:16px}.login-card :deep(.tth-logo-full){width:108px}.login-shell h1{font-size:23px}.login-card-heading{margin-bottom:24px}.login-shell .login-access-note{font-size:10px}.login-stage{gap:22px}}
@media(prefers-reduced-motion:reduce){.login-shell input,.login-shell .login-submit{transition:none}}
</style>
