<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { Pencil } from 'lucide-vue-next'
import BaseDialog from '../../shared/components/BaseDialog.vue'
import AccountPasswordViewer from './AccountPasswordViewer.vue'
import SupplyRelations from './SupplyRelations.vue'
import { getAccount, type DirectoryAccount } from './directory-api'
const props = defineProps<{ id: string }>()
const emit = defineEmits<{ close: []; edit: [account: DirectoryAccount] }>()
const account = ref<DirectoryAccount | null>(null)
const tab = ref<'info' | 'supplies'>('info')
const supplyBusy = ref(false)
const loading = ref(true); const error = ref(''); let active = true
const roles: Record<string, string> = { SHIPPER: 'Shipper', SUPPLIER: 'Nhà cung cấp', RETAILER_OWNER: 'Đại lý' }
const formatTime = (value?: string | null) => value ? new Date(value).toLocaleString('vi-VN') : 'Chưa ghi nhận'
async function load() {
  loading.value = true; error.value = ''
  try { const data = await getAccount(props.id); if (active) account.value = data }
  catch (e) { if (active) error.value = e instanceof Error ? e.message : 'Không tải được tài khoản' }
  finally { if (active) loading.value = false }
}
onMounted(load); onBeforeUnmount(() => { active = false })
</script>
<template>
  <BaseDialog title="Thông tin tài khoản" :busy="supplyBusy" :wide="tab === 'supplies'" @close="emit('close')">
    <p v-if="loading" role="status">Đang tải thông tin…</p>
    <div v-else-if="error" role="alert"><p>{{ error }}</p><button class="ops-button secondary" @click="load">Thử lại</button></div>
    <template v-else-if="account">
      <div v-if="account.role === 'SUPPLIER'" class="account-tabs" aria-label="Nội dung nhà cung cấp">
        <button :class="{ active: tab === 'info' }" :aria-pressed="tab === 'info'" :disabled="supplyBusy" @click="tab = 'info'">Thông tin tài khoản</button>
        <button :class="{ active: tab === 'supplies' }" :aria-pressed="tab === 'supplies'" :disabled="supplyBusy" @click="tab = 'supplies'">Mặt hàng cung ứng</button>
      </div>
      <template v-if="tab === 'info'">
      <dl class="account-facts">
        <div><dt>Tên</dt><dd>{{ account.name }}</dd></div>
        <div><dt>Tên tài khoản</dt><dd>{{ account.username }}</dd></div>
        <div><dt>Vai trò</dt><dd>{{ roles[account.role] }} <small>{{ account.role }}</small></dd></div>
        <div><dt>Trạng thái</dt><dd>{{ account.active ? 'Hoạt động' : 'Đã khóa' }}</dd></div>
        <div><dt>Thời gian tạo</dt><dd>{{ formatTime(account.createdAt) }}</dd></div>
        <div><dt>Cập nhật gần nhất</dt><dd>{{ formatTime(account.updatedAt) }}</dd></div>
        <div v-if="account.role === 'SUPPLIER'"><dt>Loại hàng cung cấp</dt><dd>{{ account.suppliedGoods || 'Chưa khai báo' }}</dd></div>
      </dl>
      <h3>Mật khẩu</h3><AccountPasswordViewer :account="account"/>
      </template>
      <template v-else>
        <SupplyRelations v-if="account.organizationId && account.organizationCount === 1" :supplier-id="account.organizationId" @busy="supplyBusy = $event"/>
        <p v-else class="ops-alert error" role="alert">Tài khoản cần liên kết với đúng một nhà cung cấp trước khi khai báo mặt hàng.</p>
      </template>
      <footer><button type="button" class="ops-button account-edit-icon" aria-label="Sửa thông tin" title="Sửa thông tin" :disabled="supplyBusy" @click="emit('edit', account)"><Pencil :size="19" aria-hidden="true"/></button></footer>
    </template>
  </BaseDialog>
</template>
<style scoped>
.account-edit-icon{width:44px;height:44px;padding:0;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0}
.account-tabs{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:24px;border-bottom:1px solid #e2e8f0;padding-bottom:12px}.account-tabs button{border:0;border-radius:8px;background:#f1f5f9;color:#475569;padding:12px 16px;font:inherit;font-size:14px;cursor:pointer}.account-tabs button.active{background:#087f8c;color:white}.account-tabs button:disabled{opacity:.5;cursor:wait}.account-tabs button:focus-visible{outline:3px solid #38bdf8;outline-offset:2px}
.account-facts{display:grid;gap:18px;margin:0 0 24px}.account-facts>div{display:grid;grid-template-columns:150px minmax(0,1fr);gap:16px}.account-facts dt{color:#64748b;font-size:14px}.account-facts dd{margin:0;overflow-wrap:anywhere;font-size:14px;font-weight:600}.account-facts small{display:block;margin-top:4px;font-size:11px;color:#64748b;font-weight:400}h3{font-size:15px;margin:0 0 12px}footer{display:flex;justify-content:flex-end;gap:10px;margin-top:24px;padding-top:20px;border-top:1px solid #e2e8f0}footer button{min-height:42px}@media(max-width:480px){.account-facts>div{grid-template-columns:1fr;gap:5px}}
</style>
