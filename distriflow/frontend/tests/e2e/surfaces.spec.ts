import { test, expect } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

const screenshots = resolve(process.cwd(), '../../docs/screenshots/surfaces')

for (const role of ['admin', 'supplier', 'retailer', 'shipper']) {
  test(`${role} decorative surfaces stay readable and contained at four sizes`, async ({ page }) => {
    mkdirSync(screenshots, { recursive: true })
    const errors: string[] = []
    page.on('pageerror', e => errors.push(e.message))
    await page.goto('/login')
    await page.getByLabel('Tên đăng nhập', { exact: true }).fill(`e2e-${role}`)
    await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
    await expect(page).not.toHaveURL(/\/login$/)
    if (role === 'admin') await page.goto('/admin/inbounds')
    const heading = ['admin', 'supplier'].includes(role) ? '.ops-page-heading h1' : role === 'retailer' ? '.retailer-intro h1' : '.shipper-page-heading h1'
    await expect(page.locator(heading).first()).toBeVisible()
    expect((await page.request.get('/brand/warehouse-lines.svg')).status()).toBe(200)
    for (const width of [1440, 1024, 390, 360]) {
      await page.setViewportSize({ width, height: 900 })
      await page.evaluate(() => document.fonts.ready)
      if (width < 768 && ['admin', 'supplier'].includes(role)) {
        await expect(page.locator('.ops-sidebar')).toHaveCSS('transform', 'matrix(1, 0, 0, 1, -248, 0)')
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
      await page.screenshot({ path: resolve(screenshots, `${role}-${width}.png`), fullPage: true })
    }
    if (['admin', 'supplier'].includes(role)) {
      await expect(page.locator('.ops-page-heading h1').first()).toHaveCSS('color', 'rgb(255, 255, 255)')
      const paint = await page.locator('.ops-page-heading').first().evaluate(el => getComputedStyle(el, '::before').pointerEvents)
      expect(paint).toBe('none')
      await page.emulateMedia({ media: 'print' })
      await expect(page.locator('.ops-page-heading h1').first()).toHaveCSS('color', 'rgb(23, 43, 58)')
    }
    expect(errors).toEqual([])
  })
}
