import { test, expect, type Page, type Browser } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { scanDocumentCartons } from './helpers/cartons'

async function portal(browser: Browser, baseURL: string | undefined, role: string) {
  const context = await browser.newContext({ baseURL })
  const page = await context.newPage()
  let websocketReady = false
  page.on('websocket', socket => {
    if (new URL(socket.url()).pathname !== '/api/v1/realtime/ws') return
    socket.on('framereceived', frame => {
      if (typeof frame.payload === 'string' && JSON.parse(frame.payload).type === 'ready') websocketReady = true
    })
  })
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập', { exact: true }).fill(`e2e-${role}`)
  await page.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await connected(page)
  await expect.poll(() => websocketReady).toBe(true)
  return page
}
async function connected(page: Page) {
  await expect(page.getByRole('button', { name: 'Thông báo thao tác', exact: true })).toHaveAttribute('title', 'Đồng bộ trực tiếp đang kết nối', { timeout: 15000 })
}
async function post(page: Page, path: string, data: unknown) {
  const profile = await (await page.request.get('/api/v1/auth/me')).json()
  const response = await page.request.post('/api/v1' + path, { data, headers: { 'X-CSRF-Token': profile.csrfToken, 'Idempotency-Key': randomUUID() } })
  expect(response.ok(), await response.text()).toBe(true)
  return response.json()
}
async function intake(supplier: Page, quantity = 7) {
  return post(supplier, '/inbound-requests/from-supplier', { lines: [{ sku_id: 'e2e-sku', quantity }] })
}

test('supplier and admin receive live inbound changes without refreshing or losing inspection edits', async ({ browser, baseURL }) => {
  const admin = await portal(browser, baseURL, 'admin')
  const supplier = await portal(browser, baseURL, 'supplier')
  try {
    await admin.goto('/admin/inbounds'); await connected(admin)
    const inbound = await intake(supplier)
    await expect(admin.getByRole('button', { name: inbound.code, exact: true })).toBeVisible({ timeout: 15000 })
    await admin.getByRole('button', { name: inbound.code, exact: true }).click()
    await admin.getByRole('button', { name: 'Duyệt nhập', exact: true }).click()
    await expect(supplier.getByRole('button', { name: inbound.code, exact: true })).toBeVisible({ timeout: 15000 })
    await supplier.getByRole('button', { name: inbound.code, exact: true }).click()
    await expect(supplier.locator('.module-detail').getByText('Đã duyệt', { exact: true })).toBeVisible({ timeout: 15000 })
    const good = admin.getByLabel('Lượng đạt E2E-SKU', { exact: true })
    const note = admin.locator('.module-workflow textarea')
    await expect(good).toHaveJSProperty('readOnly', true)
    await note.fill('Đang kiểm tra, không xóa ghi chú')
    const other = await intake(supplier, 8)
    await expect(admin.getByRole('status', { name: 'Trạng thái đồng bộ' })).toContainText('giữ nguyên phần đang nhập', { timeout: 15000 })
    await expect(good).toHaveValue('0'); await expect(note).toHaveValue('Đang kiểm tra, không xóa ghi chú')
    await note.fill('')
    // The list remains inert behind the native detail dialog, but must still refresh.
    await expect(admin.locator('.module-code-button').filter({ hasText: other.code })).toBeVisible({ timeout: 15000 })
    await expect(admin.getByRole('button', { name: 'Ghi nhận kiểm nhận', exact: true })).toBeVisible()
    await admin.screenshot({ path: 'test-results/realtime-inbound-admin.png', fullPage: true })
  } finally { await admin.context().close(); await supplier.context().close() }
})

test('admin catalog edits appear automatically at the retailer while preserving its search', async ({ browser, baseURL }) => {
  const admin = await portal(browser, baseURL, 'admin')
  const retailer = await portal(browser, baseURL, 'retailer')
  try {
    const code = 'RT-' + randomUUID().slice(0, 8)
    await retailer.getByRole('searchbox', { name: 'Tìm sản phẩm', exact: true }).fill(code)
    await post(admin, '/supply-relationships/by-code', { supplier_id: 'e2e-supplier-org', sku_code: code, product_name: 'Hàng kiểm thử đồng bộ', storage_grade: 5 })
    await expect(retailer.getByRole('article', { name: code, exact: true })).toBeVisible({ timeout: 15000 })
    await expect(retailer.getByRole('searchbox', { name: 'Tìm sản phẩm', exact: true })).toHaveValue(code)
  } finally { await admin.context().close(); await retailer.context().close() }
})

test('a reconnect fetches changes made during an offline gap', async ({ browser, baseURL }) => {
  const admin = await portal(browser, baseURL, 'admin')
  const supplier = await portal(browser, baseURL, 'supplier')
  try {
    await admin.goto('/admin/inbounds'); await connected(admin)
    await admin.context().setOffline(true)
    const inbound = await intake(supplier)
    await admin.context().setOffline(false)
    await connected(admin)
    await expect(admin.getByRole('button', { name: inbound.code, exact: true })).toBeVisible({ timeout: 15000 })
    await expect(admin.getByRole('button', { name: inbound.code, exact: true })).toHaveCount(1)
  } finally { await admin.context().close(); await supplier.context().close() }
})

test('assignment, shipper scans, warehouse confirmation and stock reach other sessions live', async ({ browser, baseURL }) => {
  const admin = await portal(browser, baseURL, 'admin')
  const supplier = await portal(browser, baseURL, 'supplier')
  const shipper = await portal(browser, baseURL, 'shipper')
  const retailer = await portal(browser, baseURL, 'retailer')
  try {
    // All writes are to the isolated SQLite fixture, using real APIs rather than browser mocks.
    const map = await (await admin.request.get('/api/v1/inventory/rack-map')).json()
    if (!map.locations?.length) await post(admin, '/inventory/rack-map/initialize', { warehouse_id: 'e2e-wh', total_positions: 10000 })
    let inbound = await intake(supplier, 20)
    inbound = await post(admin, `/inbound-requests/${inbound.id}/review`, { version: inbound.version, accepted: true, note: '' })
    inbound = await scanDocumentCartons(admin, 'inbound', inbound.id)
    inbound = await post(admin, `/inbound-requests/${inbound.id}/receive`, { version: inbound.version, note: '', lines: inbound.lines.map((line: { id: string; quantity: number }) => ({ line_id: line.id, good: line.quantity, quarantined: 0 })) })
    await post(admin, `/inbound-requests/${inbound.id}/putaway`, { version: inbound.version })
    await retailer.getByRole('searchbox', { name: 'Tìm sản phẩm', exact: true }).fill('E2E-SKU')
    const product = retailer.getByRole('article', { name: 'E2E-SKU', exact: true })
    await expect(product.getByRole('button')).toBeEnabled({ timeout: 15000 })
    const availability = await (await retailer.request.get('/api/v1/inventory/availability')).json()
    const before = availability.find((p: { id: string }) => p.id === 'e2e-sku').available
    let outbound = await post(retailer, '/outbound-requests', { owner_id: 'e2e-owner', warehouse_id: 'e2e-wh', shipper_mode: 'DISTRIFLOW', shipper_id: '', lines: [{ sku_id: 'e2e-sku', quantity: 3 }] })
    outbound = await post(admin, `/outbound-requests/${outbound.id}/approve`, { version: outbound.version })
    await expect(product.locator('.retailer-availability')).toHaveText(`${(before - 3).toLocaleString('vi-VN')} Thùng`, { timeout: 15000 })
    outbound = await scanDocumentCartons(admin, 'outbound', outbound.id)
    outbound = await post(admin, `/outbound-requests/${outbound.id}/pick`, { version: outbound.version })
    outbound = await post(admin, `/outbound-requests/${outbound.id}/pack`, { version: outbound.version, package_count: 3 })
    let task = await (await admin.request.get(`/api/v1/pickup-tasks/${outbound.taskId}`)).json()
    task = await post(admin, `/pickup-tasks/${task.id}/assign`, { version: task.version, shipper_id: 'e2e-shipper' })
    await shipper.goto(`/shipper/tasks?task=${task.id}`); await connected(shipper)
    await admin.goto(`/admin/handovers/${task.id}`); await connected(admin)
    await shipper.getByRole('button', { name: 'Nhận nhiệm vụ', exact: true }).click()
    await shipper.getByRole('button', { name: 'Tôi đã đến kho', exact: true }).click()
    for (const code of task.packages) {
      await shipper.getByLabel('Mã kiện', { exact: true }).fill(code)
      await shipper.getByRole('button', { name: 'Đối chiếu kiện', exact: true }).click()
    }
    await expect(admin.getByText('Đã đối chiếu', { exact: true }).first()).toBeVisible({ timeout: 15000 })
    await shipper.getByRole('button', { name: 'Xác nhận nhận hàng', exact: true }).click()
    await expect(admin.getByRole('button', { name: 'Xác nhận tại kho', exact: true })).toBeEnabled({ timeout: 15000 })
    await admin.getByRole('button', { name: 'Xác nhận tại kho', exact: true }).click()
    await admin.getByRole('dialog', { name: 'Xác nhận thao tác', exact: true }).getByRole('button', { name: 'Xác nhận', exact: true }).click()
    await expect(shipper.getByRole('button', { name: 'Tôi đã đến đại lý', exact: true })).toBeVisible({ timeout: 15000 })
    await retailer.goto(`/retailer/outbounds?request=${outbound.id}`); await connected(retailer)
    await expect(retailer.getByRole('button', { name: 'Xác nhận đã nhận hàng', exact: true })).toHaveCount(0)
    const stockAfterIssue = await (await admin.request.get('/api/v1/inventory/balances')).json()
    await shipper.getByRole('button', { name: 'Tôi đã đến đại lý', exact: true }).click()
    await shipper.getByRole('dialog', { name: 'Xác nhận thao tác', exact: true }).getByRole('button', { name: 'Xác nhận', exact: true }).click()
    await expect(shipper.getByRole('button', { name: 'Xác nhận đã giao hàng', exact: true })).toBeVisible()
    await shipper.getByRole('button', { name: 'Xác nhận đã giao hàng', exact: true }).click()
    await shipper.getByRole('dialog', { name: 'Xác nhận thao tác', exact: true }).getByRole('button', { name: 'Xác nhận', exact: true }).click()
    await expect(retailer.getByRole('button', { name: 'Xác nhận đã nhận hàng', exact: true })).toBeVisible({ timeout: 15000 })
    await expect(admin.locator('.ops-title-tags .badge')).toHaveText('Đã giao · Chờ đại lý xác nhận', { timeout: 15000 })
    await expect(admin.getByText('Đã xác nhận', { exact: true })).toBeVisible()
    await retailer.getByRole('button', { name: 'Xác nhận đã nhận hàng', exact: true }).click()
    await retailer.getByRole('dialog', { name: 'Xác nhận thao tác', exact: true }).getByRole('button', { name: 'Xác nhận', exact: true }).click()
    await expect(retailer.locator('.module-detail .badge')).toHaveText('Hoàn thành')
    await expect(admin.locator('.ops-title-tags .badge')).toHaveText('Hoàn thành', { timeout: 15000 })
    await expect(shipper.getByText('Đại lý đã xác nhận nhận hàng. Đơn hoàn thành.', { exact: true })).toBeVisible({ timeout: 15000 })
    expect(await (await admin.request.get('/api/v1/inventory/balances')).json()).toEqual(stockAfterIssue)
    await admin.screenshot({ path: 'test-results/delivery-admin-completed.png', fullPage: true })
    await retailer.screenshot({ path: 'test-results/delivery-retailer-completed.png', fullPage: true })
    await shipper.setViewportSize({ width: 390, height: 844 })
    await shipper.screenshot({ path: 'test-results/delivery-shipper-completed.png', fullPage: true })
  } finally { for (const page of [admin, supplier, shipper, retailer]) await page.context().close() }
})

test('revoking a shipper session disconnects its stream and returns it to login', async ({ browser, baseURL }) => {
  const admin = await portal(browser, baseURL, 'admin')
  const shipper = await portal(browser, baseURL, 'shipper')
  try {
    const profile = await (await admin.request.get('/api/v1/directory/e2e-shipper')).json()
    await post(admin, '/directory/e2e-shipper/update', { version: profile.version, username: 'e2e-shipper', name: 'Shipper kiểm thử cập nhật' })
    await expect(shipper).toHaveURL(/\/login$/, { timeout: 15000 })
  } finally { await admin.context().close(); await shipper.context().close() }
})

test('SSE fallback keeps pages synchronized when WebSocket is unavailable', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL })
  await context.addInitScript(() => Object.defineProperty(window, 'WebSocket', { value: undefined }))
  const admin = await context.newPage()
  const supplier = await portal(browser, baseURL, 'supplier')
  try {
    await admin.goto('/login')
    await admin.getByLabel('Tên đăng nhập', { exact: true }).fill('e2e-admin')
    await admin.getByLabel('Mật khẩu', { exact: true }).fill('e2e-only-password-29')
    await admin.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
    await connected(admin)
    await admin.goto('/admin/inbounds'); await connected(admin)
    const inbound = await intake(supplier, 2)
    await expect(admin.getByRole('button', { name: inbound.code, exact: true })).toBeVisible({ timeout: 15000 })
  } finally { await context.close(); await supplier.context().close() }
})
