import { defineConfig } from '@playwright/test'
import config from './playwright.brand.config'
export default defineConfig({
  ...config,
  testMatch: ['branding.spec.ts', 'modules-workflow.spec.ts', 'pagination-feedback.spec.ts'],
})
