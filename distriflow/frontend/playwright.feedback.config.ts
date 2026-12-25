import { defineConfig } from '@playwright/test'
import config from './playwright.brand.config'
export default defineConfig({
  ...config,
  testMatch: ['branding.spec.ts', 'modules-workflow.spec.ts', 'pagination-feedback.spec.ts', 'realtime.spec.ts', 'password-view.spec.ts', 'rack-map.spec.ts', 'notifications.spec.ts', 'qr-scan.spec.ts', 'cartons.spec.ts', 'inbound-scanner.spec.ts', 'surfaces.spec.ts', 'central-warehouse.spec.ts', 'account-dialogs.spec.ts', 'catalog-layout.spec.ts', 'location-navigation.spec.ts', 'supplier-account-supplies.spec.ts', 'dashboard-layout.spec.ts', 'dispatch-dialog.spec.ts', 'stock-document-dialogs.spec.ts', 'account-avatar.spec.ts'],
})
