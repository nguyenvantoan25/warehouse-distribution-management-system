import type { RouteRecordRaw } from 'vue-router'
export const retailerRoutes: RouteRecordRaw[] = [{
  path: '/retailer', component: () => import('./RetailerLayout.vue'),
  meta: { portal: 'retailer', access: 'catalog.read' },
  children: [
    { path: '', redirect: '/retailer/inventory' },
    { path: 'outbounds', component: () => import('../../features/retailer/RetailerOutboundManagement.vue'), meta: { access: 'outbound.read' } },
    { path: 'inventory', component: () => import('../../features/retailer/RetailerCatalog.vue'), meta: { access: 'inventory.read' } },
    { path: 'tracking', component: () => import('../../features/retailer/RetailerTracking.vue'), meta: { access: 'outbound.read' } },
    { path: 'cart', redirect: { path: '/retailer/outbounds', query: { tab: 'draft' } }, meta: { access: 'outbound.create' } },
  ],
}]
