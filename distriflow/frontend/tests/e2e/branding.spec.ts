import { test, expect } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

const screenshots = resolve(process.cwd(), '../../docs/screenshots/branding')
mkdirSync(screenshots, { recursive: true })
const brandName = 'TTH Logistics'

test('original logo and favicon load on login at desktop and mobile sizes', async ({ page }) => {
  await page.goto('/login')
  expect((await page.request.get('/logo-tth-clean.png')).status()).toBe(200)
  await expect(page).toHaveTitle(/TTH Logistics/)
  await expect(page.locator('.tth-brand-name small')).toHaveCount(0)
  await expect(page.locator('link[rel="icon"]')).toHaveAttribute('href', '/logo-tth-clean.png')
  for (const width of [1440, 390, 360]) {
    await page.setViewportSize({ width, height: 900 })
    await expect(page.getByRole('img', { name: brandName, exact: true })).toBeVisible()
    await expect.poll(() => page.locator('.tth-logo-full').evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await page.screenshot({ path: resolve(screenshots, `login-${width}.png`), fullPage: true })
  }
})

for (const role of ['admin', 'dispatch', 'supplier', 'retailer', 'shipper']) {
  test(`${role} uses the shared TTH logo without horizontal overflow`, async ({ page }) => {
    await page.goto('/login')
    await page.getByLabel('Tên đăng nhập', { exact: true }).fill(`e2e-${role}`)
    await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
    await expect(page).not.toHaveURL(/\/login$/)
    await expect(page.getByRole('img', { name: brandName, exact: true })).toBeVisible()
    await expect(page.locator('.tth-brand-symbol image')).toHaveAttribute('href', '/logo-tth-clean.png')
    await expect(page.locator('.tth-brand-name small')).toHaveCount(0)
    await expect(page.locator('body')).not.toContainText(/\bdemo\b/i)
    await expect(page.locator('.ops-page-heading > div > p')).toHaveCount(0)
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({ path: resolve(screenshots, `${role}-desktop.png`), fullPage: true })
    await page.setViewportSize({ width: 390, height: 844 })
    if (['admin', 'dispatch', 'supplier'].includes(role)) await page.getByRole('button', { name: 'Mở menu', exact: true }).click()
    await expect(page.getByRole('img', { name: brandName, exact: true })).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await page.screenshot({ path: resolve(screenshots, `${role}-mobile.png`), fullPage: true })
  })
}
