import { test, expect, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

async function login(page: Page, role: string) {
  await page.context().clearCookies()
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill(`e2e-${role}`)
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).not.toHaveURL(/\/login$/)
}

async function post(page: Page, path: string, data: unknown) {
  const me = await (await page.request.get('/api/v1/auth/me')).json()
  const response = await page.request.post(`/api/v1${path}`, {
    data, headers: { 'X-CSRF-Token': me.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
  })
  expect(response.ok(), await response.text()).toBe(true)
  return response.json()
}

test('account records and all three groups contain status but no warehouse field', async ({ page }) => {
  await login(page, 'admin')
  for (const group of ['shipper', 'supplier', 'retailer']) {
    await page.goto(`/admin/accounts?group=${group}`)
    await expect(page.locator('th', { hasText: 'Trạng thái' })).toBeVisible()
    await expect(page.locator('thead').first()).not.toContainText('Kho')
    await expect(page.locator('.ops-loading')).toHaveCount(0)
    const response = await page.request.get('/api/v1/directory')
    expect(response.ok()).toBe(true)
    const data = await response.json()
    expect(data.accounts.every((a: Record<string, unknown>) => !('warehouseName' in a) && !('warehouse_scope' in a))).toBe(true)
    const role = { shipper: 'SHIPPER', supplier: 'SUPPLIER', retailer: 'RETAILER_OWNER' }[group]
    const account = data.accounts.find((a: { role: string }) => a.role === role)
    const edit = page.getByRole('button', { name: `Sửa ${account.username}`, exact: true })
    const remove = page.getByRole('button', { name: `Xóa ${account.username}`, exact: true })
    for (const button of [edit, remove]) {
      await expect(button).toHaveText('')
      await expect(button.locator('svg')).toHaveCount(1)
      await expect(button).toHaveAttribute('title', await button.getAttribute('aria-label') as string)
    }
    await edit.focus()
    await page.keyboard.press('Enter')
    await expect(page.getByLabel('Tên', { exact: true })).toHaveValue(account.name)
    await page.getByRole('button', { name: 'Hủy sửa', exact: true }).click()
    await remove.click()
    const confirmation = page.getByRole('dialog', { name: 'Xác nhận thao tác', exact: true })
    await expect(confirmation).toContainText(account.username)
    await confirmation.getByRole('button', { name: 'Hủy', exact: true }).click()
    await expect(remove).toBeVisible()
    if (group === 'shipper') {
      const directory = resolve(process.cwd(), '../../docs/screenshots/central-warehouse')
      mkdirSync(directory, { recursive: true })
      await page.screenshot({ path: resolve(directory, 'account-status-desktop.png'), fullPage: true })
      await page.setViewportSize({ width: 390, height: 844 })
      await expect(page.locator('.ops-sidebar')).toHaveCSS('transform', 'matrix(1, 0, 0, 1, -248, 0)')
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
      await page.screenshot({ path: resolve(directory, 'account-status-mobile.png'), fullPage: true })
      await page.setViewportSize({ width: 1440, height: 900 })
    }
  }
})

test('retailer submits multiple SKUs to the central warehouse without choosing a warehouse', async ({ page, browser }) => {
  test.setTimeout(90000)
  await login(page, 'admin')
  await post(page, '/inventory/rack-map/initialize', { warehouse_id: 'e2e-wh', total_positions: 10000 })
  await login(page, 'supplier')
  let doc = await post(page, '/inbound-requests/from-supplier', {
    lines: [{ sku_id: 'e2e-sku', quantity: 1 }, { sku_id: 'e2e-second', quantity: 1 }],
  })
  const labels = await (await page.request.get(`/api/v1/inbound-requests/${doc.id}/cartons`)).json()
  await login(page, 'admin')
  doc = await post(page, `/inbound-requests/${doc.id}/review`, { version: doc.version })
  const mobile = await browser.newContext({ baseURL: 'http://127.0.0.1:5176' })
  try {
    const profile = await (await mobile.request.post('/api/v1/auth/inbound-scanner-login', {
      data: { username: 'e2e-admin', password: 'e2e-only-password-29' },
    })).json()
    for (const label of labels.items) {
      const response = await mobile.request.post(`/api/v1/inbound-scanner/${doc.id}/scan`, {
        data: { version: doc.version, code: label.code },
        headers: { 'X-CSRF-Token': profile.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
      })
      expect(response.ok(), await response.text()).toBe(true)
      doc = await response.json()
    }
  } finally { await mobile.close() }
  doc = await (await page.request.get(`/api/v1/inbound-requests/${doc.id}/detail`)).json()
  doc = await post(page, `/inbound-requests/${doc.id}/receive`, {
    version: doc.version, lines: doc.lines.map((line: { id: string }) => ({ line_id: line.id, good: 1, quarantined: 0 })),
  })
  await post(page, `/inbound-requests/${doc.id}/putaway`, { version: doc.version })
  await login(page, 'retailer')
  for (const sku of ['E2E-SKU', 'E2E-SECOND']) {
    await page.getByRole('article', { name: sku, exact: true }).getByRole('button').click()
    await page.getByRole('dialog').getByRole('button', { name: 'Thêm vào phiếu xuất', exact: true }).click()
  }
  await page.getByRole('navigation', { name: 'Điều hướng đại lý', exact: true }).getByRole('link', { name: 'Quản lý phiếu xuất', exact: true }).click()
  await expect(page.getByRole('article')).toHaveCount(2)
  await expect(page.getByLabel('Kho xuất', { exact: true })).toHaveCount(0)
  const saved = page.waitForResponse(r => r.url().endsWith('/api/v1/outbound-requests') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Gửi phiếu xuất lên kho', exact: true }).click()
  const response = await saved
  expect(response.status()).toBe(201)
  const outbound = await response.json()
  expect(outbound.warehouseId).toBe('e2e-wh')
  expect(outbound.lines).toHaveLength(2)
  expect(outbound.lines.every((line: { quantity: number }) => line.quantity === 1)).toBe(true)
})
