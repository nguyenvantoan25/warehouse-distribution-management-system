import { test, expect, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

async function login(page: Page, role: string) {
  await page.context().clearCookies()
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-' + role)
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).not.toHaveURL(/\/login$/)
}
async function post(page: Page, path: string, data: unknown) {
  const me = await (await page.request.get('/api/v1/auth/me')).json()
  const response = await page.request.post('/api/v1' + path, { data, headers: { 'X-CSRF-Token': me.csrfToken, 'Idempotency-Key': crypto.randomUUID() } })
  expect(response.ok(), await response.text()).toBe(true)
  return response.json()
}
async function scan(page: Page, code: string, count: number, total: number) {
  await page.getByLabel('Mã Thùng', { exact: true }).fill(code)
  await page.getByRole('button', { name: 'Ghi nhận Thùng', exact: true }).click()
  await expect(page.locator('.carton-heading')).toContainText(`${count} / ${total} Thùng đã quét`)
  await expect(page.getByRole('button', { name: 'Ghi nhận Thùng', exact: true })).toBeDisabled()
}

test('mobile-only inbound scans update admin before warehouse outbound and shipper handover', async ({ page }) => {
  test.setTimeout(120000)
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  const screenshots = resolve(process.cwd(), '../../docs/screenshots/cartons')
  mkdirSync(screenshots, { recursive: true })
  await login(page, 'admin')
  await post(page, '/inventory/rack-map/initialize', { warehouse_id: 'e2e-wh', total_positions: 10000 })
  await login(page, 'supplier')
  const inbound = await post(page, '/inbound-requests/from-supplier', { lines: [{ sku_id: 'e2e-sku', quantity: 3 }] })
  await page.goto(`/supplier/inbounds?request=${inbound.id}`)
  await expect(page.locator('.carton-heading')).toContainText('0 / 3 Thùng')
  const labels = await (await page.request.get(`/api/v1/inbound-requests/${inbound.id}/cartons`)).json()
  const codes = labels.items.map((item: { code: string }) => item.code) as string[]
  expect(new Set(codes).size).toBe(3)
  await page.getByRole('button', { name: 'In tem trang này', exact: true }).click()
  const dialog = page.getByRole('dialog', { name: 'Tem QR từng Thùng', exact: true })
  await expect(dialog.locator('img')).toHaveCount(3, { timeout: 20000 })
  await expect(dialog.getByRole('button', { name: 'In tem QR', exact: true })).toBeEnabled()
  await page.screenshot({ path: resolve(screenshots, 'supplier-labels.png'), fullPage: true })
  await dialog.getByRole('button', { name: 'Đóng tem QR', exact: true }).click()
  await expect(page.getByLabel('Mã Thùng', { exact: true })).toHaveCount(0)

  await login(page, 'admin')
  await page.goto(`/admin/inbounds?request=${inbound.id}`)
  await page.getByRole('button', { name: 'Duyệt nhập', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true })).toBeDisabled()
  await expect(page.getByLabel('Mã Thùng', { exact: true })).toHaveCount(0)
  const mobile = await page.context().browser()!.newContext({ baseURL: 'http://127.0.0.1:5176' })
  try {
    const profile = await (await mobile.request.post('/api/v1/auth/inbound-scanner-login', { data: { username: 'e2e-admin', password: 'e2e-only-password-29' } })).json()
    let current = await (await mobile.request.get(`/api/v1/inbound-scanner/${inbound.id}`)).json()
    for (let i = 0; i < codes.length; i++) {
      const response = await mobile.request.post(`/api/v1/inbound-scanner/${inbound.id}/scan`, {
        data: { version: current.version, code: codes[i] },
        headers: { 'X-CSRF-Token': profile.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
      })
      expect(response.ok(), await response.text()).toBe(true)
      current = await response.json()
      expect(current.progress.scanned).toBe(i + 1)
    }
    await expect(page.locator('.carton-heading')).toContainText('3 / 3 Thùng đã quét', { timeout: 15000 })
  } finally { await mobile.close() }
  await expect(page.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true })).toBeEnabled()
  await page.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true }).click()
  await page.getByRole('button', { name: 'Xác nhận nhập kho & tự xếp vị trí', exact: true }).click()
  await expect(page.locator('.module-detail')).toContainText('K01-T01-C001')
  await page.screenshot({ path: resolve(screenshots, 'warehouse-inbound.png'), fullPage: true })

  await login(page, 'retailer')
  const out = await post(page, '/outbound-requests', { owner_id: 'e2e-owner', warehouse_id: 'e2e-wh', lines: [{ sku_id: 'e2e-sku', quantity: 3 }] })
  await login(page, 'admin')
  await page.goto(`/admin/outbounds?request=${out.id}`)
  await page.getByRole('button', { name: 'Duyệt & giữ hàng', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Xác nhận soạn xong', exact: true })).toBeDisabled()
  for (let i = 0; i < codes.length; i++) await scan(page, codes[i]!, i + 1, 3)
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('.ops-sidebar')).toHaveCSS('transform', 'matrix(1, 0, 0, 1, -248, 0)')
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }))
  await page.screenshot({ path: resolve(screenshots, 'warehouse-outbound-mobile.png'), fullPage: true })
  await page.getByRole('button', { name: 'Xác nhận soạn xong', exact: true }).click()
  await expect(page.getByLabel('Số kiện đóng gói')).toHaveCount(0)
  await page.getByRole('button', { name: 'Đóng kiện & tạo nhiệm vụ', exact: true }).click()
  await expect(page.getByRole('link', { name: 'Xem phiếu bàn giao', exact: true })).toBeVisible()
  const document = await (await page.request.get(`/api/v1/outbound-requests/${out.id}/detail`)).json()
  let task = await (await page.request.get(`/api/v1/pickup-tasks/${document.taskId}`)).json()
  expect(task.packages.sort()).toEqual(codes.sort())
  task = await post(page, `/pickup-tasks/${task.id}/assign`, { version: task.version, shipper_id: 'e2e-shipper' })
  await login(page, 'shipper')
  task = await post(page, `/pickup-tasks/${task.id}/respond`, { version: task.version, accepted: true })
  task = await post(page, `/pickup-tasks/${task.id}/arrive`, { version: task.version })
  for (const code of codes) task = await post(page, `/pickup-tasks/${task.id}/scan`, { version: task.version, package_code: code })
  task = await post(page, `/pickup-tasks/${task.id}/shipper-confirm`, { version: task.version })
  await login(page, 'admin')
  task = await post(page, `/pickup-tasks/${task.id}/warehouse-confirm`, { version: task.version })
  expect(task.status).toBe('handed_over')
  const balances = await (await page.request.get('/api/v1/inventory/balances')).json()
  expect(balances.filter((row: { skuCode: string }) => row.skuCode === 'E2E-SKU').reduce((n: number, row: { onHand: number }) => n + row.onHand, 0)).toBe(0)
  expect(errors).toEqual([])
})

test('admin inbound panel is read-only and cannot confirm before mobile scans finish', async ({ page }) => {
  await login(page, 'supplier')
  let doc = await post(page, '/inbound-requests/from-supplier', { lines: [{ sku_id: 'e2e-sku', quantity: 1 }] })
  await login(page, 'admin')
  doc = await post(page, `/inbound-requests/${doc.id}/review`, { version: doc.version })
  await page.goto(`/admin/inbounds?request=${doc.id}`)
  await expect(page.getByLabel('Mã Thùng', { exact: true })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Ghi nhận Thùng', exact: true })).toHaveCount(0)
  await expect(page.locator('.carton-camera')).toHaveCount(0)
  await expect(page.locator('.carton-heading')).toContainText('0 / 1 Thùng đã quét')
  await expect(page.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true })).toBeDisabled()
})
