<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Plus, RefreshCw, Pencil, Trash2 } from 'lucide-vue-next'
import AccountEditorDialog from './AccountEditorDialog.vue'
import AccountDetailDialog from './AccountDetailDialog.vue'
import PaginationBar from '../../shared/components/PaginationBar.vue'
import { usePagination } from '../../shared/composables/usePagination'
import { useNotice } from '../../shared/feedback/notifications'
import { confirmAction } from '../../shared/feedback/confirm'
import { useLiveRefresh } from '../../shared/realtime/useLiveRefresh'
import { deleteAccount, getDirectory, type DirectoryAccount, type DirectoryData, type ManagedRole } from './directory-api'

const groups: { key: string; role: ManagedRole; label: string }[] = [
  { key: 'shipper', role: 'SHIPPER', label: 'Shipper' },
  { key: 'supplier', role: 'SUPPLIER', label: 'Nhà cung cấp' },
  { key: 'retailer', role: 'RETAILER_OWNER', label: 'Đại lý' },
]
const route = useRoute(); const router = useRouter()
const group = computed(() => groups.find(g => g.key === route.query.group) ?? groups[0]!)
const data = ref<DirectoryData>({ accounts: [], unlinkedPartners: [] })
const loading = ref(true); const busy = ref(false); const error = useNotice('error'); const notice = useNotice(); const search = ref('')
const editing = ref<DirectoryAccount | null>(null)
const editorOpen = ref(false); const selectedId = ref('')
const rows = computed(() => data.value.accounts.filter(a => a.role === group.value.role &&
  [a.username, a.name, a.suppliedGoods ?? ''].join(' ').toLocaleLowerCase('vi').includes(search.value.toLocaleLowerCase('vi'))))
const unlinked = computed(() => group.value.role === 'SHIPPER' ? [] : data.value.unlinkedPartners.filter(p => p.kind === (group.value.role === 'SUPPLIER' ? 'SUPPLIER' : 'RETAILER')))
function closeEditor() { editorOpen.value = false; editing.value = null }
function add() { editing.value = null; selectedId.value = ''; editorOpen.value = true }
function edit(account: DirectoryAccount) { selectedId.value = ''; editing.value = account; editorOpen.value = true }
function view(account: DirectoryAccount) { if (!busy.value) selectedId.value = account.id }
watch(() => group.value.key, () => { closeEditor(); selectedId.value = ''; search.value = ''; error.value = ''; notice.value = '' })
async function load(silent: unknown = false) {
  silent = silent === true
  if (!silent) loading.value = true; error.value = ''
  try { data.value = await getDirectory() }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không tải được tài khoản và đối tác' }
  finally { loading.value = false }
}
async function saved() { closeEditor(); await load(); notice.value = 'Đã lưu tài khoản và thông tin đối tác.' }
async function remove(account: DirectoryAccount) {
  if (!await confirmAction('Xóa tài khoản ' + account.username + '? Tài khoản sẽ ngừng đăng nhập; lịch sử và chứng từ vẫn được giữ.')) return
  busy.value = true; error.value = ''; notice.value = ''
  try { await deleteAccount(account); await load(); notice.value = 'Đã xóa khỏi danh sách sử dụng và thu hồi phiên đăng nhập. Lịch sử được giữ nguyên.' }
  catch (e) { error.value = e instanceof Error ? e.message : 'Không xóa được tài khoản' }
  finally { busy.value = false }
}
const { items: accountRows, page: accountPage, pageSize: accountSize } = usePagination(rows, () => [search.value, group.value.key])
onMounted(load)
useLiveRefresh(['accounts', 'catalog'], () => load(true), () => loading.value || busy.value || editorOpen.value || !!selectedId.value)
</script>
<template>
  <div class="ops-page-heading"><div><h1>Tài khoản & đối tác</h1></div>
    <div class="ops-actions"><button type="button" class="ops-icon-button directory-action directory-add" :aria-label="'Thêm ' + group.label.toLowerCase()" :title="'Thêm ' + group.label.toLowerCase()" :disabled="loading || busy" @click="add"><Plus :size="20" aria-hidden="true"/></button><button class="ops-button secondary" :disabled="loading || busy" @click="load"><RefreshCw :size="15"/> Làm mới</button></div>
  </div>
  <div class="module-tabs"><button v-for="g in groups" :key="g.key" :class="{ active: group.key === g.key }" :disabled="busy" @click="router.replace({ path: '/admin/accounts', query: { group: g.key } })">{{ g.label }}</button></div>
  <p v-if="error" class="ops-alert error" role="alert">{{ error }}</p><p v-if="notice" class="ops-alert" role="status">{{ notice }}</p>
  <p v-if="loading" class="ops-loading">Đang tải tài khoản và đối tác…</p>
  <div v-else class="directory-list">
    <section class="ops-panel"><div class="ops-panel-heading"><h2>{{ group.label }} ({{ rows.length }})</h2><input v-model="search" class="ops-compact-input" aria-label="Tìm tài khoản hoặc đối tác" placeholder="Tìm tên, tài khoản…"/></div>
      <div class="ops-table-wrap"><table class="ops-table"><thead><tr><th>Tên</th><th>Tài khoản</th><th v-if="group.role === 'SUPPLIER'">Loại hàng cung cấp</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
        <tbody><tr v-for="account in accountRows" :key="account.id" class="directory-row" @click="view(account)"><td>{{ account.name }}</td><td><button class="directory-account-link" :aria-label="'Xem tài khoản ' + account.username" @click.stop="view(account)">{{ account.username }}</button></td><td v-if="group.role === 'SUPPLIER'">{{ account.suppliedGoods || 'Chưa khai báo' }}</td><td>{{ account.active ? 'Hoạt động' : 'Đã khóa' }}</td><td><div class="ops-actions directory-actions"><button type="button" class="ops-icon-button directory-action" :aria-label="`Sửa ${account.username}`" :title="`Sửa ${account.username}`" :disabled="busy" @click.stop="edit(account)"><Pencil :size="17" aria-hidden="true"/></button><button type="button" class="ops-icon-button directory-action directory-action-delete" :aria-label="`Xóa ${account.username}`" :title="`Xóa ${account.username}`" :disabled="busy" @click.stop="remove(account)"><Trash2 :size="17" aria-hidden="true"/></button></div></td></tr>
          <tr v-if="!rows.length"><td :colspan="group.role === 'SUPPLIER' ? 5 : 4" class="ops-empty">Chưa có tài khoản phù hợp.</td></tr>
        </tbody></table></div><PaginationBar v-model:page="accountPage" v-model:page-size="accountSize" :total="rows.length" label="tài khoản"/>
    </section>

  </div>
  <AccountEditorDialog v-if="editorOpen" :key="editing?.id ?? group.key" :role="group.role" :label="group.label" :account="editing" :partners="unlinked" @close="closeEditor" @saved="saved"/>
  <AccountDetailDialog v-if="selectedId" :key="selectedId" :id="selectedId" @close="selectedId = ''" @edit="edit"/>
</template>
<style scoped>
.directory-list{min-width:0}.directory-row{cursor:pointer}.directory-row:hover{background:#f5fafb}.directory-account-link{padding:4px 0;border:0;background:none;color:#087f8c;font:inherit;text-align:left;cursor:pointer}.directory-account-link:hover{text-decoration:underline}.directory-account-link:focus-visible{outline:3px solid #087f8c;outline-offset:3px}.directory-add{width:40px;min-height:40px;background:#087f8c;color:#fff;border-color:#087f8c}.directory-add:hover:not(:disabled){background:#066571;color:#fff}.module-tabs{flex-wrap:wrap}.ops-panel-heading{flex-wrap:wrap}.ops-compact-input{max-width:100%}
.directory-actions{flex-wrap:nowrap;gap:8px}.directory-action{flex:0 0 36px;border-color:#e2e8f0;background:#fff;color:#087f8c}.directory-action:hover:not(:disabled){background:#edf8f8;border-color:#b8dadd;color:#066571}.directory-action-delete{color:#b42318}.directory-action-delete:hover:not(:disabled){background:#fff1f0;border-color:#fecaca;color:#991b1b}.directory-action:focus-visible{outline:3px solid #087f8c;outline-offset:2px}.directory-action:disabled{opacity:.45;cursor:not-allowed}@media(pointer:coarse){.directory-action{width:44px;min-height:44px;flex-basis:44px}}
</style>
