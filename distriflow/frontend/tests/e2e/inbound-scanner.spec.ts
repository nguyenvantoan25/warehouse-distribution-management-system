import { test, expect } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

test('mobile scan-only session reports 0/100 → 1/100 → 100/100 to admin without completing receipt', async ({ page, browser, baseURL }) => {
  test.setTimeout(120000)
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-admin')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).toHaveURL(/\/admin\/dashboard$/)
  const admin = await (await page.request.get('/api/v1/auth/me')).json()
  const supplier = await browser.newContext({ baseURL })
  const mobile = await browser.newContext({ baseURL })
  try {
    const s = await (await supplier.request.post('/api/v1/auth/login', { data: { username: 'e2e-supplier', password: 'e2e-only-password-29' } })).json()
    let receipt = await (await supplier.request.post('/api/v1/inbound-requests/from-supplier', {
      data: { lines: [{ sku_id: 'e2e-sku', quantity: 100 }] }, headers: { 'X-CSRF-Token': s.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
    })).json()
    receipt = await (await page.request.post(`/api/v1/inbound-requests/${receipt.id}/review`, {
      data: { version: receipt.version, accepted: true }, headers: { 'X-CSRF-Token': admin.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
    })).json()
    const codes = await (await page.request.get(`/api/v1/inbound-requests/${receipt.id}/cartons?limit=100`)).json()
    await page.goto(`/admin/inbounds?request=${receipt.id}`)
    await expect(page.locator('.carton-heading')).toContainText('0 / 100 Thùng đã quét')
    await expect(page.getByLabel('Mã Thùng', { exact: true })).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true })).toBeDisabled()
    const session = await (await mobile.request.post('/api/v1/auth/inbound-scanner-login', { data: { username: 'e2e-admin', password: 'e2e-only-password-29' } })).json()
    expect(session.access).toEqual(['inbound.scan'])
    expect((await mobile.request.post(`/api/v1/inbound-requests/${receipt.id}/receive`, {
      data: {}, headers: { 'X-CSRF-Token': session.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
    })).status()).toBe(403)
    let current = await (await mobile.request.get(`/api/v1/inbound-scanner/${receipt.id}`)).json()
    const scan = (body: unknown, key = crypto.randomUUID()) => mobile.request.post(`/api/v1/inbound-scanner/${receipt.id}/scan`, {
      data: body, headers: { 'X-CSRF-Token': session.csrfToken, 'Idempotency-Key': key },
    })
    const body = { version: current.version, code: codes.items[0].code }, key = crypto.randomUUID()
    current = await (await scan(body, key)).json()
    expect(current.progress).toEqual({ scanned: 1, total: 100 })
    expect((await (await scan(body, key)).json()).progress.scanned).toBe(1)
    expect((await scan({ version: current.version, code: codes.items[0].code })).status()).toBe(409)
    await expect(page.locator('.carton-heading')).toContainText('1 / 100 Thùng đã quét', { timeout: 15000 })
    const screenshots = resolve(process.cwd(), '../../docs/screenshots/inbound-scanner')
    mkdirSync(screenshots, { recursive: true })
    await page.screenshot({ path: resolve(screenshots, 'admin-progress-1-of-100.png'), fullPage: true })
    for (const item of codes.items.slice(1)) {
      const response = await scan({ version: current.version, code: item.code })
      expect(response.ok(), await response.text()).toBe(true)
      current = await response.json()
    }
    expect(current.progress).toEqual({ scanned: 100, total: 100 })
    expect(current.status).toBe('approved')
    expect(current.canScan).toBe(false)
    await expect(page.locator('.carton-heading')).toContainText('100 / 100 Thùng đã quét', { timeout: 15000 })
    await expect(page.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true })).toBeEnabled()
    await page.screenshot({ path: resolve(screenshots, 'admin-progress-100-of-100.png'), fullPage: true })
    expect((await (await page.request.get(`/api/v1/inbound-requests/${receipt.id}/detail`)).json()).status).toBe('approved')
  } finally { await mobile.close(); await supplier.close() }
})
