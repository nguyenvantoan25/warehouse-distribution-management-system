<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { LayoutDashboard, FileText, Truck, ChevronDown, Menu, LogOut, Bell, Search, Warehouse, Users, ArrowDownToLine, ArrowUpRight, MapPin, UserRound } from 'lucide-vue-next'
import { auth, can, logout } from '../../app/access'
import { useOperations } from '../handover/useOperations'
import DistriFlowLogo from '../../shared/components/DistriFlowLogo.vue'
import AccountProfileDialog from '../accounts/AccountProfileDialog.vue'
import { restoreSession } from '../../app/access'
const profileOpen = ref(false), profileLoading = ref(false)
const accountMenu = ref<HTMLDetailsElement|null>(null)
async function openProfile() {
  if(profileLoading.value)return
  profileLoading.value=true
  try { await restoreSession(); if(auth.user) { if(accountMenu.value)accountMenu.value.open=false;profileOpen.value=true } }
  catch { /* The API client reports a visible error; keep the menu available for retry. */ }
  finally {profileLoading.value=false}
}
const route = useRoute(); const router = useRouter()
const mobileOpen = ref(false); const quickSearch = ref('')
const { tasks, load } = useOperations()
const pending = computed(() => tasks.value.filter(task => task.status === 'pending_confirmations'))
const pageTitles: Record<string, string> = { '/admin/dashboard': 'Tổng quan', '/admin/dispatch': 'Điều phối vận chuyển', '/admin/catalog': 'Danh mục & vị trí', '/admin/partners': 'Đối tác', '/admin/inbounds': 'Nhập kho', '/admin/outbounds': 'Xuất kho', '/admin/inventory': 'Tồn kho' }
const page = computed(() => pageTitles[route.path] ?? (route.params.id ? 'Chi tiết bàn giao' : 'Phiếu bàn giao'))
pageTitles['/admin/accounts'] = 'Tài khoản & đối tác'
const roles: Record<string, string> = { WAREHOUSE_ADMIN: 'Quản trị kho' }
const name = computed(() => auth.user?.username ?? '')
const initials = computed(() => name.value.slice(0,2).toUpperCase())
async function leave() { await logout(); await router.replace('/login') }
function search() { if (quickSearch.value.trim()) { router.push({ path: '/admin/handovers', query: { q: quickSearch.value.trim() } }); quickSearch.value = '' } }
function closeMenu() { mobileOpen.value = false }
import NotificationBell from '../../shared/components/NotificationBell.vue'
</script>
<template>
  <div class="ops-shell" :class="{ 'sidebar-open': mobileOpen }">
    <button v-if="mobileOpen" class="ops-mobile-overlay" aria-label="Đóng menu" @click="closeMenu"/>
    <aside class="ops-sidebar">
      <RouterLink class="ops-brand" to="/admin/dashboard" @click="closeMenu"><DistriFlowLogo dark/></RouterLink>
      <div class="ops-nav">
        <span class="ops-nav-label">KHÔNG GIAN QUẢN TRỊ</span>
        <RouterLink to="/admin/dashboard" class="ops-nav-item" :class="{ selected: route.path === '/admin/dashboard' }" @click="closeMenu"><LayoutDashboard :size="17"/> Tổng quan</RouterLink>
        <RouterLink to="/admin/handovers" class="ops-nav-item" :class="{ selected: route.path.includes('/handovers') }" @click="closeMenu"><FileText :size="17"/> Phiếu bàn giao<span v-if="pending.length" class="ops-nav-counter">{{ pending.length }}</span></RouterLink>
        <RouterLink v-if="can('dispatch.assign')" to="/admin/dispatch" class="ops-nav-item" :class="{ selected: route.path === '/admin/dispatch' }" @click="closeMenu"><Truck :size="17"/> Điều phối vận chuyển</RouterLink>
        <RouterLink v-if="can('inbound.manage')" to="/admin/inbounds" class="ops-nav-item" active-class="selected" @click="closeMenu"><ArrowDownToLine :size="17"/> Nhập kho</RouterLink>
        <RouterLink v-if="can('outbound.manage')" to="/admin/outbounds" class="ops-nav-item" active-class="selected" @click="closeMenu"><ArrowUpRight :size="17"/> Xuất kho</RouterLink>
        <RouterLink v-if="can('inventory.read')" to="/admin/inventory" class="ops-nav-item" active-class="selected" @click="closeMenu"><Warehouse :size="17"/> Tồn kho</RouterLink>
        <RouterLink v-if="can('catalog.manage')" to="/admin/catalog" class="ops-nav-item" active-class="selected" @click="closeMenu"><MapPin :size="17"/> Danh mục & vị trí</RouterLink>
        <RouterLink v-if="can('accounts.manage')" to="/admin/accounts" class="ops-nav-item ops-nav-divider" :class="{ selected: route.path === '/admin/accounts' }" @click="closeMenu"><Users :size="17"/> Tài khoản & đối tác</RouterLink>
      </div>
    </aside>
    <div class="ops-workspace">
      <header class="ops-topbar">
        <button class="ops-icon-button ops-mobile-menu" aria-label="Mở menu" @click="mobileOpen = !mobileOpen"><Menu :size="19"/></button>
        <div class="ops-header-title"><p>TTH Logistics <span>/</span> {{ page }}</p><h1>{{ page }}</h1></div>
        <div class="ops-topbar-right">
          <form class="ops-quick-search" @submit.prevent="search"><Search :size="15"/><input v-model="quickSearch" aria-label="Tìm kiếm nhanh" placeholder="Tìm kiếm nhanh…"/></form>
          <NotificationBell/>
          <details ref="accountMenu" class="ops-account"><summary aria-label="Menu tài khoản"><span class="ops-avatar"><img v-if="auth.user?.avatarUrl" :src="auth.user.avatarUrl" alt="Ảnh đại diện của tôi" style="width:100%;height:100%;object-fit:cover;border-radius:50%"/><template v-else>{{ initials }}</template></span><ChevronDown :size="14"/></summary><div class="ops-account-menu"><b>{{ name }}</b><small>{{ roles[auth.user?.role ?? ''] }}</small><button :disabled="profileLoading" @click="openProfile"><UserRound :size="15"/> Thông tin tài khoản</button><button @click="leave"><LogOut :size="15"/> Đăng xuất</button></div></details>
        </div>
      </header>
      <main class="ops-main"><RouterView/></main><AccountProfileDialog v-if="profileOpen" @close="profileOpen = false"/>
    </div>
  </div>
</template>
