import { test, expect, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

// Synthetic fixtures are intercepted in this test browser only, never inserted into the real database.
async function login(page: Page, role: string) {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill(`e2e-${role}`)
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).not.toHaveURL(/\/login$/)
}
const fixtures = Array.from({ length: 25 }, (_, i) => ({
  id: `paging-${i + 1}`, code: `PAGE-${String(i + 1).padStart(3, '0')}`, name: `Hàng ${i + 1}`,
  ownerId: 'e2e-owner', baseUnit: 'Thùng', unit: 'Thùng', available: 100,
  ownerName: 'Đại lý kiểm thử', warehouseId: 'e2e-wh', warehouseName: 'Kho kiểm thử',
  status: 'submitted', version: 1, createdAt: '2026-01-01T08:00:00Z', lines: [],
}))

test('shared pager is compact by container width, supports numbered keyboard navigation and hides unnecessary controls', async ({ page }) => {
  const products = Array.from({ length: 125 }, (_, i) => ({
    ...fixtures[0], id: `layout-paging-${i}`, code: `PAGER-${String(i + 1).padStart(3, '0')}`, name: `Hàng phân trang ${i + 1}`,
  }))
  await page.route('**/api/v1/skus', route => route.fulfill({ json: products }))
  await login(page, 'admin')
  await page.goto('/admin/catalog')
  const pager = page.getByRole('navigation', { name: 'Phân trang danh mục', exact: true })
  await expect(pager).toContainText('125 kết quả')
  await page.setViewportSize({ width: 1440, height: 900 })
  await expect(pager.getByRole('button', { name: 'Trang 1 danh mục', exact: true })).toHaveAttribute('aria-current', 'page')
  await pager.getByRole('button', { name: 'Trang 13 danh mục', exact: true }).focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('cell', { name: 'PAGER-125', exact: true })).toBeVisible()
  await expect(pager.getByRole('button', { name: 'Trang 13 danh mục', exact: true })).toHaveAttribute('aria-current', 'page')
  await expect(pager.getByRole('button', { name: 'Trang tiếp theo danh mục', exact: true })).toBeDisabled()
  const screenshots = resolve(process.cwd(), '../../docs/screenshots/pagination')
  mkdirSync(screenshots, { recursive: true })
  for (const width of [1440, 1024, 390, 360]) {
    await page.setViewportSize({ width, height: 900 })
    if (width < 768) await expect(page.locator('.ops-sidebar')).toHaveCSS('transform', 'matrix(1, 0, 0, 1, -248, 0)')
    expect(await pager.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await pager.screenshot({ path: resolve(screenshots, `pager-${width}.png`) })
    if (width === 1440) await expect(pager.locator('.df-pagination-numbers')).toBeVisible()
    else {
      await expect(pager.locator('.df-pagination-numbers')).toBeHidden()
      await expect(pager.locator('.df-pagination-compact')).toBeVisible()
    }
    await pager.screenshot({ path: resolve(screenshots, `pager-${width}.png`) })
  }
  await pager.getByRole('button', { name: 'Trang trước danh mục', exact: true }).click()
  await expect(page.getByRole('cell', { name: 'PAGER-111', exact: true })).toBeVisible()
  await page.getByLabel('Tìm danh mục', { exact: true }).fill('PAGER-125')
  await expect(pager.locator('.df-pagination-pages')).toHaveCount(0)
  await expect(pager).toContainText('1–1 / 1 kết quả')
  await page.getByLabel('Tìm danh mục', { exact: true }).fill('không có kết quả phân trang')
  await expect(pager).toHaveCount(0)
  await page.getByLabel('Tìm danh mục', { exact: true }).fill('')
  await pager.getByRole('combobox').selectOption('50')
  await expect(pager).toContainText('1–50 / 125 kết quả')
})

test('single-page lists retain page size selection so users can return to smaller pages', async ({ page }) => {
  await page.route('**/api/v1/skus', route => route.fulfill({ json: fixtures }))
  await login(page, 'admin')
  await page.goto('/admin/catalog')
  const pager = page.getByRole('navigation', { name: 'Phân trang danh mục', exact: true })
  await pager.getByRole('combobox').selectOption('50')
  await expect(pager.locator('.df-pagination-pages')).toHaveCount(0)
  await expect(pager).toContainText('1–25 / 25 kết quả')
  await pager.getByRole('combobox').selectOption('10')
  await expect(pager.getByRole('button', { name: 'Trang tiếp theo danh mục', exact: true })).toBeEnabled()
})

for (const role of ['admin', 'supplier', 'retailer']) {
  test(`${role} paginates all request documents and changes page size`, async ({ page }) => {
    const inbound = role !== 'retailer'
    await page.route(`**/api/v1/${inbound ? 'inbound' : 'outbound'}-requests`, route => route.fulfill({ json: fixtures }))
    await login(page, role)
    await page.goto(role === 'admin' ? '/admin/inbounds' : `/${role}/${inbound ? 'inbounds' : 'outbounds'}`)
    const pager = page.getByRole('navigation', { name: 'Phân trang yêu cầu', exact: true })
    await expect(page.getByRole('button', { name: 'PAGE-001', exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'PAGE-011', exact: true })).toHaveCount(0)
    await pager.getByRole('button', { name: 'Trang tiếp theo yêu cầu', exact: true }).click()
    await expect(page.getByRole('button', { name: 'PAGE-011', exact: true })).toBeVisible()
    await pager.getByRole('button', { name: 'Trang tiếp theo yêu cầu', exact: true }).click()
    await expect(page.getByRole('button', { name: 'PAGE-025', exact: true })).toBeVisible()
    await expect(pager.getByRole('button', { name: 'Trang tiếp theo yêu cầu', exact: true })).toBeDisabled()
    await pager.getByRole('combobox').selectOption('20')
    await expect(page.getByRole('button', { name: 'PAGE-001', exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'PAGE-020', exact: true })).toBeVisible()
  })
}

test('admin catalog resets pagination after filtering', async ({ page }) => {
  await page.route('**/api/v1/skus', route => route.fulfill({ json: fixtures }))
  await login(page, 'admin')
  await page.goto('/admin/catalog')
  await page.getByRole('button', { name: 'Trang tiếp theo danh mục', exact: true }).click()
  await expect(page.getByRole('cell', { name: 'PAGE-011', exact: true })).toBeVisible()
  await page.getByRole('searchbox', { name: 'Tìm danh mục', exact: true }).fill('PAGE-025')
  await expect(page.getByRole('cell', { name: 'PAGE-025', exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Trang trước danh mục', exact: true })).toHaveCount(0)
})

test('retailer product catalog paginates without horizontal overflow', async ({ page }) => {
  await page.route('**/api/v1/inventory/availability', route => route.fulfill({ json: fixtures }))
  await login(page, 'retailer')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: 'Trang tiếp theo sản phẩm', exact: true }).click()
  await expect(page.getByRole('article', { name: 'PAGE-011', exact: true })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})

const tasks = fixtures.map(row => ({ ...row, status: 'ready_for_handover', packages: ['PKG'], shipperAccepted: false, arrivedAtWarehouse: false, scannedCodes: [], shipperId: '', shipperName: '' }))
test('admin dispatch selects only the current page and retains selections across pages', async ({ page }) => {
  await page.route('**/api/v1/pickup-tasks', route => route.fulfill({ json: tasks }))
  await login(page, 'admin')
  await page.goto('/admin/dispatch')
  await page.getByRole('checkbox', { name: 'Chọn tất cả trên trang', exact: true }).check()
  await expect(page.locator('.ops-selection-summary')).toContainText('10')
  await page.getByRole('button', { name: 'Trang tiếp theo phiếu phân bổ', exact: true }).click()
  await expect(page.getByRole('checkbox', { name: 'Chọn tất cả trên trang', exact: true })).not.toBeChecked()
  await page.getByRole('checkbox', { name: 'Chọn PAGE-011', exact: true }).check()
  await expect(page.locator('.ops-selection-summary')).toContainText('11')
  await page.getByRole('button', { name: 'Trang trước phiếu phân bổ', exact: true }).click()
  await expect(page.getByRole('checkbox', { name: 'Chọn tất cả trên trang', exact: true })).toBeChecked()
  await page.getByRole('checkbox', { name: 'Chọn tất cả trên trang', exact: true }).uncheck()
  await expect(page.locator('.ops-selection-summary b')).toHaveText('1')
})

test('shipper pages assigned tasks and completed history separately', async ({ page }) => {
  await page.route('**/api/v1/pickup-tasks', route => route.fulfill({ json: tasks.map(row => ({ ...row, status: 'completed', shipperAccepted: true, arrivedAtWarehouse: true, scannedCodes: ['PKG'] })) }))
  await login(page, 'shipper')
  await expect(page.locator('#task option')).toHaveCount(10)
  await page.getByRole('button', { name: 'Trang tiếp theo nhiệm vụ', exact: true }).click()
  await expect(page.locator('#task')).toHaveValue('paging-11')
  await page.getByRole('navigation', { name: 'Shipper', exact: true }).getByRole('button', { name: 'Lịch sử', exact: true }).click()
  await page.getByRole('button', { name: 'Trang tiếp theo lịch sử nhiệm vụ', exact: true }).click()
  await expect(page.locator('.task')).toContainText('PAGE-011')
  await expect(page.locator('.task')).not.toContainText('PAGE-001')
})

for (const role of ['admin', 'supplier', 'retailer', 'shipper']) {
  test(`${role} shows a real failed request in a popup and session history`, async ({ page }) => {
    await login(page, role)
    const path = role === 'supplier' ? 'inbound-requests' : role === 'retailer' ? 'inventory/availability' : 'pickup-tasks'
    await page.route(`**/api/v1/${path}`, route => route.fulfill({ status: 503, json: { error: { message: 'Kiểm thử mất kết nối dịch vụ' } } }))
    await page.reload()
    const popup = page.locator('.df-toast-host').getByRole('alert')
    await expect(popup).toContainText('Kiểm thử mất kết nối dịch vụ')
    await page.getByRole('button', { name: 'Thông báo thao tác', exact: true }).click()
    const history = page.getByRole('region', { name: 'Lịch sử thông báo', exact: true })
    await expect(history).toContainText('Kiểm thử mất kết nối dịch vụ')
    await page.keyboard.press('Escape')
    await expect(history).toHaveCount(0)
    await page.setViewportSize({ width: 390, height: 844 })
    await page.getByRole('button', { name: 'Thông báo thao tác', exact: true }).click()
    const bounds = await history.boundingBox()
    expect(bounds!.x).toBeGreaterThanOrEqual(0)
    expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(390)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: `test-results/notifications-${role}-mobile.png`, fullPage: true })
  })
}

test('confirmation cancels safely by button and Escape without sending a command', async ({ page }) => {
  await login(page, 'admin')
  await page.goto('/admin/accounts?group=shipper')
  let writes = 0
  await page.route('**/api/v1/directory/**', async route => {
    if (route.request().method() !== 'GET') { writes++; await route.fulfill({ status: 500, json: {} }) }
    else await route.continue()
  })
  const remove = page.getByRole('button', { name: /^Xóa / }).first()
  await remove.click()
  const dialog = page.getByRole('dialog', { name: 'Xác nhận thao tác', exact: true })
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'Hủy', exact: true })).toBeFocused()
  await dialog.getByRole('button', { name: 'Hủy', exact: true }).click()
  await expect(dialog).toBeHidden()
  await remove.click()
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
  expect(writes).toBe(0)
})
