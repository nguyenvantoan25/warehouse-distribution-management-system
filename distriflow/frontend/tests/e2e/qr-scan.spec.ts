import { test, expect, type Page, type Browser } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import QRCode from 'qrcode'
import { scanDocumentCartons } from './helpers/cartons'

async function portal(browser: Browser, baseURL: string | undefined, role: string) {
  const context = await browser.newContext({ baseURL })
  const page = await context.newPage()
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-' + role)
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Thông báo thao tác', exact: true })).toBeVisible()
  return page
}
async function post(page: Page, path: string, data: unknown) {
  const me = await (await page.request.get('/api/v1/auth/me')).json()
  const response = await page.request.post('/api/v1' + path, { data, headers: { 'X-CSRF-Token': me.csrfToken, 'Idempotency-Key': randomUUID() } })
  expect(response.ok(), await response.text()).toBe(true)
  return response.json()
}
async function setup(browser: Browser, baseURL: string | undefined, count = 3) {
  const admin = await portal(browser, baseURL, 'admin'), supplier = await portal(browser, baseURL, 'supplier'), retailer = await portal(browser, baseURL, 'retailer'), shipper = await portal(browser, baseURL, 'shipper')
  await post(admin, '/inventory/rack-map/initialize', { warehouse_id: 'e2e-wh', total_positions: 10000 })
  let inbound = await post(supplier, '/inbound-requests/from-supplier', { lines: [{ sku_id: 'e2e-sku', quantity: 20 }] })
  inbound = await post(admin, `/inbound-requests/${inbound.id}/review`, { version: inbound.version, accepted: true, note: '' })
  inbound = await scanDocumentCartons(admin, 'inbound', inbound.id)
  inbound = await post(admin, `/inbound-requests/${inbound.id}/receive`, { version: inbound.version, note: '', lines: inbound.lines.map((l: { id: string; quantity: number }) => ({ line_id: l.id, good: l.quantity, quarantined: 0 })) })
  await post(admin, `/inbound-requests/${inbound.id}/putaway`, { version: inbound.version })
  let out = await post(retailer, '/outbound-requests', { owner_id: 'e2e-owner', warehouse_id: 'e2e-wh', shipper_mode: 'DISTRIFLOW', shipper_id: '', lines: [{ sku_id: 'e2e-sku', quantity: count }] })
  for (const action of ['approve', 'pick', 'pack']) {
    if (action === 'pick') out = await scanDocumentCartons(admin, 'outbound', out.id)
    out = await post(admin, `/outbound-requests/${out.id}/${action}`, { version: out.version, ...(action === 'pack' ? { package_count: count } : {}) })
  }
  let task = await (await admin.request.get(`/api/v1/pickup-tasks/${out.taskId}`)).json()
  task = await post(admin, `/pickup-tasks/${task.id}/assign`, { version: task.version, shipper_id: 'e2e-shipper' })
  task = await post(shipper, `/pickup-tasks/${task.id}/respond`, { version: task.version, accepted: true })
  task = await post(shipper, `/pickup-tasks/${task.id}/arrive`, { version: task.version })
  await shipper.goto(`/shipper/tasks?task=${task.id}`)
  await expect(shipper.locator('#task')).toHaveValue(task.id)
  await shipper.getByRole('navigation', { name: 'Shipper', exact: true }).getByRole('button', { name: 'Quét mã', exact: true }).click()
  return { admin, supplier, retailer, shipper, task, async close() { for (const page of [admin, supplier, retailer, shipper]) await page.context().close() } }
}
async function fakeCamera(page: Page) {
  await page.evaluate(() => {
    const state = window as unknown as { qrFrame: string; qrOpened: number; qrClosed: number }
    state.qrFrame = ''; state.qrOpened = 0; state.qrClosed = 0
    Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { configurable: true, value: async () => {
      state.qrOpened++
      const canvas = document.createElement('canvas'); canvas.width = 640; canvas.height = 480
      const context = canvas.getContext('2d')!
      let previous = '', image: HTMLImageElement | null = null
      function draw() {
        context.fillStyle = '#fff'; context.fillRect(0, 0, 640, 480)
        if (state.qrFrame !== previous) { previous = state.qrFrame; image = previous ? new Image() : null; if (image) image.src = previous }
        if (image?.complete && image.naturalWidth) context.drawImage(image, 192, 112, 256, 256)
      }
      draw()
      const interval = setInterval(draw, 80)
      const stream = canvas.captureStream(12)
      for (const track of stream.getTracks()) { const stop = track.stop.bind(track); track.stop = () => { clearInterval(interval); state.qrClosed++; stop() } }
      return stream
    } })
  })
}
async function present(page: Page, code: string) {
  const image = await QRCode.toDataURL(code, { width: 256, margin: 4, errorCorrectionLevel: 'M' })
  await page.evaluate(value => { (window as unknown as { qrFrame: string }).qrFrame = value }, image)
  await page.getByRole('button', { name: 'Mở camera quét QR', exact: true }).click()
}
const screenshots = resolve(process.cwd(), '../../docs/screenshots/qr-scan')
mkdirSync(screenshots, { recursive: true })

test('real QR frames and manual input use the same scoped API without duplicate progress or stock changes', async ({ browser, baseURL }) => {
  const env = await setup(browser, baseURL)
  const { admin, shipper, task } = env
  try {
    const stockBefore = await (await admin.request.get('/api/v1/inventory/balances')).json()
    await admin.goto(`/admin/handovers/${task.id}`)
    await admin.getByRole('button', { name: 'Tem QR kiện hàng', exact: true }).click()
    const dialog = admin.getByRole('dialog', { name: 'Tem QR kiện hàng', exact: true })
    await expect(dialog.locator('img')).toHaveCount(3)
    await expect(dialog.getByRole('button', { name: 'In tem QR', exact: true })).toBeEnabled()
    await admin.screenshot({ path: resolve(screenshots, 'warehouse-qr-labels.png'), fullPage: true })
    await admin.emulateMedia({ media: 'print' })
    await expect(admin.locator('#app')).toHaveCSS('display', 'none')
    await expect(dialog.locator('img').first()).toBeVisible()
    await admin.emulateMedia({ media: 'screen' })
    await admin.keyboard.press('Escape')
    await expect(dialog).toHaveCount(0)
    await expect(admin.locator('body')).not.toHaveClass(/qr-label-printing/)
    await fakeCamera(shipper)
    await shipper.setViewportSize({ width: 390, height: 844 })
    await shipper.getByRole('button', { name: 'Mở camera quét QR', exact: true }).click()
    await expect(shipper.locator('.qr-live')).toBeVisible()
    await shipper.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }))
    await shipper.screenshot({ path: resolve(screenshots, 'shipper-camera.png'), fullPage: true })
    await shipper.getByRole('button', { name: 'Dừng camera', exact: true }).click()
    let requests = 0
    shipper.on('request', req => { if (req.method() === 'POST' && req.url().endsWith('/scan')) requests++ })
    await present(shipper, task.packages[0])
    await expect(shipper.locator('.progress')).toHaveText('Đã quét 1/3 kiện', { timeout: 15000 })
    await expect(shipper.locator('.qr-live')).toHaveCount(0)
    await present(shipper, task.packages[0])
    await expect(shipper.locator('.notice')).toContainText('Tiến độ không thay đổi')
    expect(requests).toBe(1)
    await present(shipper, 'UNRELATED-QR')
    await expect(shipper.locator('.notice')).toContainText('không thuộc nhiệm vụ')
    expect(requests).toBe(1)
    await shipper.getByLabel('Mã kiện', { exact: true }).fill(task.packages[1])
    await shipper.getByRole('button', { name: 'Đối chiếu kiện', exact: true }).click()
    await expect(shipper.locator('.progress')).toHaveText('Đã quét 2/3 kiện')
    await present(shipper, task.packages[2])
    await expect(shipper.locator('.progress')).toHaveText('Đã quét 3/3 kiện')
    await expect(shipper.getByRole('button', { name: 'Xác nhận nhận hàng', exact: true })).toBeEnabled()
    await expect(shipper.getByRole('button', { name: 'Mở camera quét QR', exact: true })).toBeDisabled()
    expect((await (await shipper.request.get(`/api/v1/pickup-tasks/${task.id}`)).json()).status).toBe('ready_for_handover')
    expect(await (await admin.request.get('/api/v1/inventory/balances')).json()).toEqual(stockBefore)
    expect(await shipper.evaluate(() => { const s = window as unknown as { qrOpened: number; qrClosed: number }; return s.qrOpened === s.qrClosed })).toBe(true)
    for (const width of [390, 360]) { await shipper.setViewportSize({ width, height: 844 }); await shipper.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })); expect(await shipper.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true); await shipper.screenshot({ path: resolve(screenshots, `shipper-scanned-${width}.png`), fullPage: true }) }
  } finally { await env.close() }
})

test('permission denial keeps manual fallback; uncertain requests retain the same retry key until reconciled', async ({ browser, baseURL }) => {
  const env = await setup(browser, baseURL, 1)
  const { shipper, task } = env
  try {
    await shipper.evaluate(() => Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { configurable: true, value: () => Promise.reject(new DOMException('Denied', 'NotAllowedError')) }))
    await shipper.getByRole('button', { name: 'Mở camera quét QR', exact: true }).click()
    await expect(shipper.getByRole('alert').filter({ hasText: 'Chưa được cấp quyền camera' })).toBeVisible()
    const keys: string[] = []
    shipper.on('request', req => { if (req.method() === 'POST' && req.url().endsWith('/scan')) keys.push(req.headers()['idempotency-key']!) })
    await shipper.route('**/pickup-tasks/*/scan', route => route.abort('failed'))
    await shipper.getByLabel('Mã kiện', { exact: true }).fill(task.packages[0])
    await shipper.getByRole('button', { name: 'Đối chiếu kiện', exact: true }).click()
    await expect(shipper.locator('.scan-sync-warning')).toBeVisible()
    await expect(shipper.locator('.progress')).toHaveText('Đã quét 0/1 kiện')
    await expect(shipper.getByRole('button', { name: 'Xác nhận nhận hàng', exact: true })).toBeDisabled()
    await shipper.unroute('**/pickup-tasks/*/scan')
    await shipper.locator('.scan-sync-warning').getByRole('button', { name: 'Tải lại nhiệm vụ', exact: true }).click()
    await expect(shipper.locator('.scan-sync-warning')).toHaveCount(0)
    await shipper.getByLabel('Mã kiện', { exact: true }).fill(task.packages[0])
    await shipper.getByRole('button', { name: 'Đối chiếu kiện', exact: true }).click()
    await expect(shipper.locator('.progress')).toHaveText('Đã quét 1/1 kiện')
    expect(keys).toHaveLength(2); expect(keys[0]).toBe(keys[1])
  } finally { await env.close() }
})

test('camera tracks close on tab change and a cancelled permission request cannot reopen camera', async ({ browser, baseURL }) => {
  const env = await setup(browser, baseURL, 1)
  const { shipper } = env
  try {
    await fakeCamera(shipper)
    await shipper.getByRole('button', { name: 'Mở camera quét QR', exact: true }).click()
    await expect(shipper.locator('.qr-live')).toBeVisible()
    await shipper.getByRole('navigation', { name: 'Shipper', exact: true }).getByRole('button', { name: 'Tài khoản', exact: true }).click()
    expect(await shipper.evaluate(() => (window as unknown as { qrClosed: number }).qrClosed)).toBe(1)
    await shipper.getByRole('navigation', { name: 'Shipper', exact: true }).getByRole('button', { name: 'Quét mã', exact: true }).click()
    await shipper.evaluate(() => {
      const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices)
      Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { configurable: true, value: () => new Promise(resolve => { (window as unknown as { releaseCamera: () => Promise<void> }).releaseCamera = async () => resolve(await original({ video: true })) }) })
    })
    await shipper.getByRole('button', { name: 'Mở camera quét QR', exact: true }).click()
    await expect(shipper.locator('.qr-starting')).toBeVisible()
    await shipper.getByRole('button', { name: 'Dừng camera', exact: true }).click()
    await shipper.evaluate(() => (window as unknown as { releaseCamera: () => Promise<void> }).releaseCamera())
    await expect(shipper.locator('.qr-live')).toHaveCount(0)
    expect(await shipper.evaluate(() => (window as unknown as { qrClosed: number }).qrClosed)).toBe(2)
  } finally { await env.close() }
})
