<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { LogOut, Store, Files, Truck } from 'lucide-vue-next'
import { auth, can, logout } from '../../app/access'
import { getRetailerOrganizations } from '../../features/retailer/api'
import DistriFlowLogo from '../../shared/components/DistriFlowLogo.vue'

const router = useRouter()
const dealer = ref('')
const accountError = ref('')
const leaving = ref(false)
const navigation = computed(() => [
  { to: '/retailer/inventory', label: 'Danh mục', permission: 'inventory.read', icon: Store },
  { to: '/retailer/outbounds', label: 'Quản lý phiếu xuất', permission: 'outbound.read', icon: Files },
  { to: '/retailer/tracking', label: 'Theo dõi bàn giao', permission: 'outbound.read', icon: Truck },
].filter(item => can(item.permission)))
onMounted(async () => {
  try {
    const organizations = await getRetailerOrganizations()
    dealer.value = organizations.length === 1 ? organizations[0]!.name : ''
  } catch { accountError.value = 'Chưa tải được tên đại lý. Đang hiển thị tên đăng nhập.' }
})
async function leave() {
  leaving.value = true
  try { await logout(); await router.replace('/login') }
  catch { accountError.value = 'Chưa đăng xuất được. Vui lòng thử lại.' }
  finally { leaving.value = false }
}
import NotificationBell from '../../shared/components/NotificationBell.vue'
</script>

<template>
  <div class="retailer-shell">
    <header class="retailer-header">
      <div class="retailer-header-inner">
        <RouterLink to="/retailer/inventory" class="retailer-brand" aria-label="TTH Logistics - Danh mục đại lý">
          <DistriFlowLogo/>
        </RouterLink>
        <nav class="retailer-navigation" aria-label="Điều hướng đại lý">
          <RouterLink v-for="item in navigation" :key="item.to" :to="item.to" active-class="is-active">{{ item.label }}</RouterLink>
        </nav>
        <div class="retailer-account"><NotificationBell/>
          <span class="retailer-dealer" :title="accountError || 'Tài khoản đại lý đang đăng nhập'">{{ dealer || auth.user?.username }}</span>
          <button class="retailer-icon" aria-label="Đăng xuất" :disabled="leaving" @click="leave"><LogOut :size="18"/></button>
        </div>
      </div>
    </header>
    <main class="retailer-main">
      <p v-if="accountError" class="ops-alert error" role="alert">{{ accountError }}</p>
      <RouterView/>
    </main>
    <nav class="retailer-mobile-nav" aria-label="Điều hướng đại lý trên điện thoại">
      <RouterLink v-for="item in navigation" :key="item.to" :to="item.to" active-class="is-active"><component :is="item.icon" :size="20"/><span>{{ item.label }}</span></RouterLink>
    </nav>
  </div>
</template>

<style>
.retailer-shell { --retailer-green:#059669; --retailer-deep:#047857; min-height:100vh; color:#0f172a; font-family:'Be Vietnam Pro',sans-serif; background:radial-gradient(ellipse at 0 10%,#d1fae5a3,transparent 30%),radial-gradient(ellipse at 100% 85%,#ccfbf17a,transparent 30%),#f8fafc; }
.retailer-header { position:sticky; top:0; z-index:30; border-bottom:1px solid #d1fae5; background:#ffffffed; backdrop-filter:blur(16px); box-shadow:0 4px 24px #05966908; }
.retailer-header-inner { max-width:1440px; min-height:68px; padding:0 28px; margin:auto; display:flex; align-items:center; justify-content:space-between; gap:24px; }
.retailer-brand { display:flex; align-items:center; gap:10px; text-decoration:none; color:#0f172a; flex-shrink:0; }
.retailer-brand strong { display:block; letter-spacing:.055em; font-size:17px; line-height:1.5; }
.retailer-brand small { display:block; color:#8ba1bf; letter-spacing:.12em; font-size:10px; font-weight:700; }
.retailer-mark { display:flex; flex-direction:column; align-items:flex-start; justify-content:center; gap:3px; width:36px; height:36px; padding-left:10px; border-radius:12px; background:#1d5cff; box-shadow:0 6px 12px #2563eb30; }
.retailer-mark i { height:5px; width:16px; background:white; border-radius:4px; }.retailer-mark i:nth-child(2){width:12px;opacity:.8}.retailer-mark i:last-child{width:8px;opacity:.6}
.retailer-navigation { position:static; inset:auto; transform:none; display:flex; width:auto; padding:0; border:0; gap:28px; background:transparent; }
.retailer-navigation a { text-decoration:none; color:#64748b; font-size:14px; font-weight:600; padding:24px 0; }.retailer-navigation a:hover,.retailer-navigation .is-active { color:var(--retailer-deep); }
.retailer-account { display:flex; align-items:center; gap:10px; min-width:0; }.retailer-dealer { padding:10px 12px; border-radius:9px; color:var(--retailer-deep); background:#ecfdf5; font-weight:700; font-size:13px; max-width:220px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.retailer-icon { min-height:40px; width:40px; padding:0; border:0; border-radius:9px; background:transparent; color:#64748b; display:inline-flex; align-items:center; justify-content:center; text-decoration:none; }.retailer-icon:hover { background:#ecfdf5; color:var(--retailer-deep); }
.retailer-main { max-width:1440px; margin:auto; padding:8px 28px 56px; }.retailer-main .ops-page-heading { margin-top:24px; }.retailer-main .ops-button:not(.secondary) { background:var(--retailer-green); box-shadow:0 4px 10px #05966920; }.retailer-main .ops-button:not(.secondary):hover { background:var(--retailer-deep); }
.retailer-shell :is(a,button,input,select):focus-visible { outline:3px solid #34d399; outline-offset:3px; }.retailer-mobile-nav { display:none; }
@media(max-width:1000px){.retailer-header-inner{gap:12px;padding:0 20px}.retailer-navigation{gap:16px}.retailer-navigation a{font-size:13px}.retailer-dealer{max-width:160px}.retailer-main{padding:16px 20px 50px}}
@media(max-width:760px){.retailer-header-inner{min-height:68px;padding:0 16px}.retailer-navigation{display:none}.retailer-brand strong{font-size:15px}.retailer-brand small{font-size:9px}.retailer-account{gap:3px}.retailer-dealer{max-width:110px;padding:8px;font-size:12px}.retailer-account>.retailer-icon:first-child{display:inline-flex}.retailer-main{padding:16px 16px 100px}.retailer-mobile-nav{position:fixed;inset:auto 0 0;transform:none;width:100%;display:flex;justify-content:space-around;border-top:1px solid #e2e8f0;padding:8px 8px max(10px,env(safe-area-inset-bottom));background:#fffffff5;backdrop-filter:blur(16px);z-index:30}.retailer-mobile-nav a{display:flex;min-height:48px;align-items:center;justify-content:center;flex-direction:column;gap:5px;text-decoration:none;color:#64748b;font-size:12px;font-weight:600}.retailer-mobile-nav .is-active{color:var(--retailer-green)}}
@media(max-width:480px){.retailer-dealer{display:none}}
</style>
