import { test, expect } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import type { RackMap, RackLocation } from '../../src/features/inventory/rack-api'
import { suggestedCode } from '../../src/features/inventory/rack-map'
import { scanDocumentCartons } from './helpers/cartons'

// Browser-only fixture. Never inserts inventory into the application database.
function mapFixture(): RackMap {
  const locations: RackLocation[] = []
  for (let row = 1; row <= 20; row++) for (let level = 1; level <= 5; level++) for (let column = 1; column <= 100; column++) {
    const status = level === 1 && row <= 3 && column <= 4 ? (row === 1 ? 'occupied' : row === 2 ? 'reserved' : 'unavailable') : 'empty'
    locations.push({ id: `${row}:${level}:${column}`, code: suggestedCode(row, level, column), row, level, column, status,
      items: status === 'empty' ? [] : [{ id: `${row}:${column}`, skuCode: `TEST-${row}-${column}`, skuName: 'Hàng kiểm thử giao diện', ownerName: 'Kho kiểm thử', unit: 'Thùng', onHand: 1,
        reserved: status === 'reserved' ? 1 : 0, unavailable: status === 'unavailable' ? 1 : 0, available: status === 'occupied' ? 1 : 0 }] })
  }
  return { warehouse: { id: 'test-warehouse', name: 'Kho kiểm thử giao diện' }, layout: { rows: 20, levels: 5, columns: 100, rackType: 'single', totalPositions: 10000 }, locations, otherLocationCount: 0, unmappedBalanceCount: 0 }
}
async function openMap(page: import('@playwright/test').Page, data: RackMap) {
  await page.route('**/api/v1/inventory/rack-map', route => route.fulfill({ json: data }))
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-admin')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).toHaveURL(/\/admin\/dashboard$/)
  await page.goto('/admin/inventory')
  await page.getByRole('button', { name: 'Bản đồ 10.000 vị trí', exact: true }).click()
  await expect(page.locator('.floor-slot')).toHaveCount(400)
}

test('inventory omits duplicate movement history and loads balances without movement requests', async ({ page }) => {
  const movementRequests: string[] = []
  page.on('request', request => {
    if (new URL(request.url()).pathname === '/api/v1/inventory/movements') movementRequests.push(request.url())
  })
  const balancesLoaded = page.waitForResponse(response => response.url().includes('/api/v1/inventory/balances') && response.request().method() === 'GET')
  await openMap(page, mapFixture())
  expect((await balancesLoaded).ok()).toBe(true)
  const historyBefore = await (await page.request.get('/api/v1/inventory/movements')).json()
  await expect(page.locator('.module-tabs button')).toHaveText(['Bản đồ 10.000 vị trí', 'Số dư tồn kho'])
  await expect(page.getByRole('button', { name: 'Lịch sử nhập / xuất', exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: 'Số dư tồn kho', exact: true }).click()
  await expect(page.getByLabel('Tìm tồn kho', { exact: true })).toBeVisible()
  const refreshed = page.waitForResponse(response => response.url().includes('/api/v1/inventory/balances') && response.request().method() === 'GET')
  await page.getByRole('button', { name: 'Làm mới', exact: true }).click()
  expect((await refreshed).ok()).toBe(true)
  await expect(page.getByRole('heading', { name: 'Giao dịch đã ghi nhận', exact: true })).toHaveCount(0)
  expect(movementRequests).toEqual([])
  expect(await (await page.request.get('/api/v1/inventory/movements')).json()).toEqual(historyBefore)
  const screenshots = resolve(process.cwd(), '../../docs/screenshots/rack-map')
  mkdirSync(screenshots, { recursive: true })
  await page.screenshot({ path: resolve(screenshots, 'inventory-without-history.png'), fullPage: true })
})

test('2D map renders real response statuses, filters and location details', async ({ page }) => {
  await openMap(page, mapFixture())
  await expect(page.locator('.rack-intro, .rack-summary')).toHaveCount(2)
  await expect(page.locator('.floor-rack')).toHaveCount(20)
  await expect(page.locator('.floor-aisle')).toHaveCount(19)
  expect(await page.locator('.floor-rack').evaluateAll(racks => racks.slice(0, -1).every(rack => rack.nextElementSibling?.classList.contains('floor-aisle')))).toBe(true)
  await expect(page.locator('.floor-slot.rack-state-occupied')).toHaveCount(4)
  await expect(page.locator('.floor-slot.rack-state-reserved')).toHaveCount(4)
  await expect(page.locator('.floor-slot.rack-state-unavailable')).toHaveCount(4)
  await expect(page.locator('.floor-slot.rack-state-empty')).toHaveCount(388)
  await page.getByRole('button', { name: 'K02-T01-C001: Có hàng đã giữ', exact: true }).click()
  await expect(page.locator('.rack-detail')).toContainText('TEST-2-1')
  await expect(page.locator('.rack-detail')).toContainText('0 Thùng')
  await page.getByLabel('Lọc trạng thái', { exact: true }).selectOption('reserved')
  await expect(page.locator('.floor-slot.dimmed')).toHaveCount(396)
  await page.getByLabel('Lọc trạng thái', { exact: true }).selectOption('')
  const screenshots = resolve(process.cwd(), '../../docs/screenshots/rack-map')
  mkdirSync(screenshots, { recursive: true })
  for (const width of [1440, 1024, 390, 360]) {
    await page.setViewportSize({ width, height: 1000 })
    if (width < 768) await expect(page.locator('.ops-sidebar')).toHaveCSS('transform', 'matrix(1, 0, 0, 1, -248, 0)')
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }))
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await page.screenshot({ path: resolve(screenshots, `floor-${width}.png`), fullPage: true })
  }
})

test('search jumps between levels and preserves elevation navigation', async ({ page }) => {
  await openMap(page, mapFixture())
  await page.getByLabel('Tìm mã vị trí / SKU / chủ hàng', { exact: true }).fill('K20-T05-C100')
  await expect(page.locator('.floor-slot.dimmed')).toHaveCount(400)
  await page.getByRole('button', { name: 'Đến kết quả đầu tiên', exact: true }).click()
  await expect(page.getByRole('button', { name: /Tầng 05 0/ })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: '081–100', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('.floor-slot.chosen')).toHaveAttribute('aria-label', 'K20-T05-C100: Chưa ghi nhận hàng')
  await page.getByRole('button', { name: 'Mặt đứng hàng', exact: true }).click()
  await expect(page.locator('.rack-slot')).toHaveCount(100)
  await expect(page.locator('.rack-slot.chosen')).toHaveAttribute('aria-label', 'K20-T05-C100: Chưa ghi nhận hàng')
  await page.getByLabel('Tìm mã vị trí / SKU / chủ hàng', { exact: true }).fill('KHONG-TON-TAI')
  await expect(page.locator('.rack-search-results')).toContainText('0 vị trí')
  await expect(page.getByRole('button', { name: 'Đến kết quả đầu tiên', exact: true })).toHaveCount(0)
})

test('floor selection and elevation stay on the same row level and column', async ({ page }) => {
  await openMap(page, mapFixture())
  await page.getByRole('button', { name: 'K02-T01-C001: Có hàng đã giữ', exact: true }).click()
  await expect(page.locator('.rack-capacity')).toContainText('100%')
  await expect(page.locator('.rack-capacity')).toContainText('1 / 1 Thùng')
  await page.getByRole('button', { name: 'Xem mặt đứng dãy này', exact: true }).click()
  await expect(page.locator('.rack-slot.chosen')).toHaveAttribute('aria-label', 'K02-T01-C001: Có hàng đã giữ')
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }))
  await page.screenshot({ path: resolve(process.cwd(), '../../docs/screenshots/rack-map/elevation-redesign.png'), fullPage: true })
  await page.getByRole('button', { name: 'K02-T05-C008: Chưa ghi nhận hàng', exact: true }).focus()
  await page.keyboard.press('Enter')
  await page.getByRole('button', { name: 'Xem trên mặt bằng', exact: true }).click()
  await expect(page.locator('.floor-slot.chosen')).toHaveAttribute('aria-label', 'K02-T05-C008: Chưa ghi nhận hàng')
  await expect(page.locator('.rack-canvas-meta')).toContainText('Cấp 1 · 1 Thùng/vị trí')
  await page.getByRole('button', { name: 'Xem mặt đứng hàng 07', exact: true }).click()
  await expect(page.locator('.rack-toolbar h3')).toContainText('Hàng 07')
  await expect(page.locator('.rack-slot.chosen')).toHaveCount(0)
  await expect(page.locator('.rack-detail')).toContainText('Chọn một ô kệ')
})

test('over-capacity data is visible without silently changing stock', async ({ page }) => {
  const data = mapFixture()
  data.locations[0]!.items[0]!.onHand = 2
  data.locations[0]!.items[0]!.available = 2
  await openMap(page, data)
  await page.getByRole('button', { name: 'K01-T01-C001: Có hàng', exact: true }).click()
  await expect(page.locator('.rack-capacity')).toContainText('200%')
  await expect(page.locator('.rack-over-capacity')).toContainText('Vượt sức chứa')
  await expect(page.locator('.rack-stock')).toContainText('2 Thùng')
})

test('unconfigured coordinates are distinct from registered empty locations', async ({ page }) => {
  const data = mapFixture()
  data.locations = data.locations.filter(l => l.id !== '8:1:10')
  await openMap(page, data)
  await expect(page.locator('.floor-slot.rack-state-unconfigured')).toHaveCount(1)
  await page.getByRole('button', { name: 'K08-T01-C010: Chưa khai báo', exact: true }).click()
  await expect(page.locator('.rack-detail')).toContainText('Chưa có ID vị trí hoặc tồn kho')
  await page.getByLabel('Lọc trạng thái', { exact: true }).selectOption('unconfigured')
  await expect(page.locator('.floor-slot.dimmed')).toHaveCount(399)
})

test('refresh retains selection and stale data is clearly marked on API failure', async ({ page }) => {
  const data = mapFixture()
  await openMap(page, data)
  await page.getByRole('button', { name: 'K01-T01-C001: Có hàng', exact: true }).click()
  await page.route('**/api/v1/inventory/rack-map', route => route.fulfill({ status: 503, json: { error: { message: 'Không kết nối được dữ liệu kho' } } }))
  await page.getByRole('button', { name: 'Tải lại bản đồ', exact: true }).click()
  await expect(page.locator('.rack-map .ops-alert[role=alert]')).toContainText('lần tải thành công gần nhất')
  await expect(page.locator('.floor-slot')).toHaveCount(400)
  await expect(page.locator('.rack-detail')).toContainText('TEST-1-1')
  data.locations[0]!.status = 'unavailable'
  data.locations[0]!.items[0]!.unavailable = 1
  data.locations[0]!.items[0]!.available = 0
  await page.route('**/api/v1/inventory/rack-map', route => route.fulfill({ json: data }))
  await page.getByRole('button', { name: 'Tải lại bản đồ', exact: true }).click()
  await expect(page.locator('.floor-slot.chosen')).toHaveClass(/rack-state-unavailable/)
  await expect(page.locator('.rack-detail')).toContainText('0 Thùng')
})

test('2D rack stock updates through real inventory events without reloading', async ({ page, browser, baseURL }) => {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-admin')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).toHaveURL(/\/admin\/dashboard$/)
  async function post(client: import('@playwright/test').Page, path: string, data: unknown) {
    const me = await (await client.request.get('/api/v1/auth/me')).json()
    const response = await client.request.post('/api/v1' + path, { data, headers: { 'X-CSRF-Token': me.csrfToken, 'Idempotency-Key': crypto.randomUUID() } })
    expect(response.ok(), await response.text()).toBe(true)
    return response.json()
  }
  await post(page, '/inventory/rack-map/initialize', { warehouse_id: 'e2e-wh', total_positions: 10000 })
  const before = await (await page.request.get('/api/v1/inventory/rack-map')).json()
  const target = before.locations.find((location: RackLocation) => location.level === 1 && location.status === 'empty')
  await page.goto('/admin/inventory')
  await page.getByRole('button', { name: 'Bản đồ 10.000 vị trí', exact: true }).click()
  const start = Math.floor((target.column - 1) / 20) * 20 + 1
  await page.getByRole('button', { name: `${String(start).padStart(3, '0')}–${String(start + 19).padStart(3, '0')}`, exact: true }).click()
  await page.getByRole('button', { name: new RegExp(`^${target.code}:`) }).click()
  await expect(page.getByRole('button', { name: 'Thông báo thao tác', exact: true })).toHaveAttribute('title', 'Đồng bộ trực tiếp đang kết nối', { timeout: 15000 })
  const context = await browser.newContext({ baseURL })
  const supplier = await context.newPage()
  try {
    await supplier.goto('/login')
    await supplier.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-supplier')
    await supplier.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
    await supplier.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
    await expect(supplier).toHaveURL(/\/supplier/)
    let inbound = await post(supplier, '/inbound-requests/from-supplier', { lines: [{ sku_id: 'e2e-sku', quantity: 11 }] })
    inbound = await post(page, `/inbound-requests/${inbound.id}/review`, { version: inbound.version, accepted: true, note: '' })
    inbound = await scanDocumentCartons(page, 'inbound', inbound.id)
    inbound = await post(page, `/inbound-requests/${inbound.id}/receive`, { version: inbound.version, note: '', lines: inbound.lines.map((line: { id: string; quantity: number }) => ({ line_id: line.id, good: line.quantity, quarantined: 0 })) })
    const stocked = await post(page, `/inbound-requests/${inbound.id}/putaway`, { version: inbound.version })
    expect(new Set(stocked.lines[0].locations.map((l: { code: string }) => l.code)).size).toBe(11)
    expect(stocked.lines[0].locations.every((l: { quantity: number }) => l.quantity === 1)).toBe(true)
    await expect(page.locator('.floor-slot.chosen')).toHaveClass(/rack-state-(occupied|reserved|unavailable)/, { timeout: 15000 })
    await expect(page.locator('.rack-detail')).toContainText('1 Thùng')
  } finally { await context.close() }
})
