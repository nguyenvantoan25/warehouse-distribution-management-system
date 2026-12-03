<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { FilePlus2 } from 'lucide-vue-next'
import { can } from '../../app/access'
import { useOutboundDraft } from './outboundDraft'
import RetailerExportDraft from './RetailerExportDraft.vue'
import OutboundPage from '../outbound/OutboundPage.vue'

const route = useRoute()
const router = useRouter()
const draft = useOutboundDraft()
const active = ref<'draft' | 'sent'>(route.query.request ? 'sent' : draft.lines.length ? 'draft' : 'sent')
watch(() => [route.query.tab, route.query.request], ([tab, request]) => {
  if (request || tab === 'sent') active.value = 'sent'
  else if (tab === 'draft' && can('outbound.create')) active.value = 'draft'
}, { immediate: true })
function select(tab: 'draft' | 'sent') { void router.replace({ path: '/retailer/outbounds', query: { tab } }) }
</script>
<template>
  <div class="ops-page-heading"><div><h1>Quản lý phiếu xuất</h1></div><RouterLink v-if="can('outbound.create')" to="/retailer/inventory" class="ops-button"><FilePlus2 :size="17"/> Chọn hàng lập phiếu</RouterLink></div>
  <div class="module-tabs" role="tablist" aria-label="Quản lý phiếu xuất"><button v-if="can('outbound.create')" id="outbound-draft-tab" role="tab" :aria-selected="active === 'draft'" :class="{ active: active === 'draft' }" aria-controls="outbound-panel" @click="select('draft')">Phiếu đang soạn<span v-if="draft.lines.length"> ({{ draft.lines.length }} SKU)</span></button><button id="outbound-sent-tab" role="tab" :aria-selected="active === 'sent'" :class="{ active: active === 'sent' }" aria-controls="outbound-panel" @click="select('sent')">Phiếu đã gửi</button></div>
  <section id="outbound-panel" role="tabpanel" :aria-labelledby="active === 'draft' ? 'outbound-draft-tab' : 'outbound-sent-tab'"><RetailerExportDraft v-if="active === 'draft' && can('outbound.create')"/><OutboundPage v-else embedded/></section>
</template>
