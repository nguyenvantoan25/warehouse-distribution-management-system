import { test, expect, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

async function login(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-admin')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page).not.toHaveURL(/\/login$/)
}

test('catalog uses the full panel width, wraps long fields and keeps phone scrolling inside the table', async ({ page }) => {
  await login(page)
  // Layout-only fixture, never written to the application database.
  const products = Array.from({ length: 25 }, (_, i) => ({
    id: `layout-${i}`, code: `LAYOUT-${String(i + 1).padStart(3, '0')}`,
    name: `Sản phẩm kiểm thử bố cục với tên dài và quy cách đóng gói đầy đủ ${i + 1}`,
    baseUnit: 'Thùng', ownerId: 'e2e-warehouse-owner', storageGrade: 5,
    storageLevels: [1], positionCapacity: 1,
  }))
  await page.route('**/api/v1/skus', route => route.fulfill({ json: products }))
  await page.goto('/admin/catalog')
  const table = page.getByRole('region', { name: 'Bảng sản phẩm', exact: true })
  await expect(table.locator('tbody tr')).toHaveCount(10)
  await expect(page.getByRole('heading', { name: 'Danh mục từ nhà cung cấp', exact: true })).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Khai báo hàng cung ứng', exact: true })).toBeVisible()
  const screenshots = resolve(process.cwd(), '../../docs/screenshots/catalog-layout')
  mkdirSync(screenshots, { recursive: true })
  for (const width of [1440, 1024, 390, 360]) {
    await page.setViewportSize({ width, height: 900 })
    if (width < 768) await expect(page.locator('.ops-sidebar')).toHaveCSS('transform', 'matrix(1, 0, 0, 1, -248, 0)')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    if (width >= 768) {
      expect(await table.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true)
      expect(await table.locator('td').evaluateAll(cells => cells.every(el => el.scrollWidth <= el.clientWidth))).toBe(true)
    } else {
      expect(await table.evaluate(el => el.scrollWidth > el.clientWidth)).toBe(true)
      await table.evaluate(el => { el.scrollLeft = el.scrollWidth })
      expect(await table.evaluate(el => el.scrollLeft)).toBeGreaterThan(0)
    }
    await page.screenshot({ path: resolve(screenshots, `products-${width}.png`), fullPage: true })
  }
  await page.getByRole('button', { name: 'Trang tiếp theo danh mục', exact: true }).click()
  await expect(table).toContainText('LAYOUT-011')
  await page.getByLabel('Tìm danh mục', { exact: true }).fill('LAYOUT-025')
  await expect(table.locator('tbody tr')).toHaveCount(1)
  await expect(table).toContainText('LAYOUT-025')
  await page.getByLabel('Tìm danh mục', { exact: true }).fill('không tồn tại')
  await expect(table).toContainText('Không tìm thấy kết quả phù hợp.')
  await page.getByLabel('Tìm danh mục', { exact: true }).fill('')
  await expect(table.locator('tbody tr')).toHaveCount(10)
})

test('catalog API error is not shown as an empty catalog and can be retried', async ({ page }) => {
  await login(page)
  await page.route('**/api/v1/skus', route => route.fulfill({ status: 500, json: { error: { code: 'TEST', message: 'Lỗi danh mục kiểm thử' } } }))
  await page.goto('/admin/catalog')
  await expect(page.locator('.catalog-error')).toContainText('Lỗi danh mục kiểm thử')
  await expect(page.getByRole('region', { name: 'Bảng sản phẩm', exact: true })).toHaveCount(0)
  await expect(page.getByText('Chưa có dữ liệu.', { exact: true })).toHaveCount(0)
  await page.unroute('**/api/v1/skus')
  await page.getByRole('button', { name: 'Thử lại', exact: true }).click()
  await expect(page.getByRole('region', { name: 'Bảng sản phẩm', exact: true })).toBeVisible()
})
