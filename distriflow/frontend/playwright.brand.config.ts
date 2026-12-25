import { defineConfig } from '@playwright/test'
import { resolve } from 'node:path'
import config from './playwright.modules.config'
export default defineConfig({
  ...config,
  testMatch: 'branding.spec.ts',
  use: { ...config.use, baseURL: 'http://127.0.0.1:5176' },
  webServer: [
    { command: `python -c "import tests.serve_e2e; import uvicorn; uvicorn.run('app.main:app', host='127.0.0.1', port=8004)"`, cwd: resolve(process.cwd(), '../backend'), url: 'http://127.0.0.1:8004/health', env: { REALTIME_ALLOWED_ORIGINS: 'http://127.0.0.1:5176' }, reuseExistingServer: false },
    { command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5176', url: 'http://127.0.0.1:5176', env: { API_PROXY_TARGET: 'http://127.0.0.1:8004' }, reuseExistingServer: false },
  ],
})
