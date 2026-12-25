import { test, expect, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import type { StockDocument } from '../../src/shared/types/documents'

function documents(): StockDocument[] {
  return Array.from({length:24},(_,i)=>({id:`stock-${i+1}`,code:`PHIEU-${i+1}`,ownerId:'owner',ownerName:'Đại lý kiểm thử',supplierName:'Nhà cung cấp kiểm thử',warehouseId:'wh',warehouseName:'Kho tổng',status:i===1?'approved':'submitted',version:1,createdAt:'2026-12-13T10:00:00Z',cartonTracking:false,lines:Array.from({length:12},(_,n)=>({id:`line-${n}`,skuId:`sku-${n}`,skuCode:`SKU-${n}`,skuName:`Sản phẩm kiểm thử ${n}`,quantity:100,unit:'Thùng'}))}))
}
async function login(page:Page, role='admin') {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập',{exact:true}).fill(`e2e-${role}`)
  await page.getByLabel('Mật khẩu',{exact:true}).fill('e2e-only-password-29')
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click()
  await expect(page).not.toHaveURL(/\/login$/)
}
async function open(page:Page,kind:'inbound'|'outbound',items=documents()) {
  await page.route(`**/api/v1/${kind}-requests`,route=>route.fulfill({json:items}))
  await login(page)
  await page.goto(`/admin/${kind}s`)
  await expect(page.getByRole('button',{name:'PHIEU-1',exact:true})).toBeVisible()
  return items
}

for(const kind of ['inbound','outbound'] as const) test(`${kind} list toolbar keeps equal-height filters aligned without oversized heading`,async({page})=>{
  await open(page,kind)
  const search=page.getByRole('searchbox',{name:'Tìm phiếu kho'})
  const status=page.getByRole('combobox',{name:'Lọc trạng thái phiếu kho'})
  const heading=page.locator('.ops-panel-heading').filter({has:search})
  const dir=resolve(process.cwd(),'../../docs/screenshots/stock-document-dialogs');mkdirSync(dir,{recursive:true})
  for(const width of [1920,1440,1024,390,360]) {
    await page.setViewportSize({width,height:1000})
    const a=(await search.boundingBox())!,b=(await status.boundingBox())!,h=(await heading.boundingBox())!
    expect(a.height).toBe(44);expect(b.height).toBe(44)
    if(width>600){expect(Math.abs(a.y-b.y)).toBeLessThan(1);expect(b.x).toBeGreaterThanOrEqual(a.x+a.width);expect(h.height).toBeLessThan(width>1100?100:150)}
    else {expect(b.y).toBeGreaterThanOrEqual(a.y+a.height);expect(h.height).toBeLessThan(200)}
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
    await heading.screenshot({path:resolve(dir,`${kind}-toolbar-${width}.png`)})
  }
})

for(const kind of ['inbound','outbound'] as const) test(`${kind} popup retains pagination, supports filters and fits desktop/mobile with visible actions`,async({page})=>{
  await open(page,kind)
  await expect(page.locator('.stock-document-dialog')).toHaveCount(0)
  await page.getByRole('button',{name:'Trang tiếp theo yêu cầu',exact:true}).click()
  const opener=page.getByRole('button',{name:'PHIEU-11',exact:true})
  await opener.click()
  const dialog=page.getByRole('dialog',{name:new RegExp(`Phiếu ${kind==='inbound'?'nhập':'xuất'} · PHIEU-11`)})
  await expect(dialog).toBeVisible()
  const action=dialog.getByRole('button',{name:kind==='inbound'?'Duyệt nhập':'Duyệt & giữ hàng',exact:true})
  const dir=resolve(process.cwd(),'../../docs/screenshots/stock-document-dialogs');mkdirSync(dir,{recursive:true})
  for(const width of [1440,1024,390,360]) {
    await page.setViewportSize({width,height:900})
    await expect(action).toBeInViewport()
    expect((await dialog.boundingBox())!.width).toBeLessThan(width)
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
    await page.screenshot({path:resolve(dir,`${kind}-${width}.png`)})
  }
  await page.keyboard.press('Escape');await expect(dialog).toHaveCount(0)
  await expect(opener).toBeFocused()
  await expect(opener).toBeVisible()
  await page.getByRole('searchbox',{name:'Tìm phiếu kho'}).fill('PHIEU-24')
  await expect(page.locator('.module-code-button')).toHaveText(['PHIEU-24'])
  await page.getByRole('searchbox',{name:'Tìm phiếu kho'}).fill('')
  await page.getByRole('combobox',{name:'Lọc trạng thái phiếu kho'}).selectOption('approved')
  await expect(page.locator('.module-code-button')).toHaveText(['PHIEU-2'])
})

test('inbound popup protects unsaved notes and pending writes, updates from command response without list refetch',async({page})=>{
  const items=await open(page,'inbound')
  let writes=0,release:()=>void=()=>{}
  await page.route('**/api/v1/inbound-requests/stock-1/review',async route=>{
    writes++;await new Promise<void>(resolve=>{release=resolve})
    await route.fulfill({json:{...items[0],version:2,status:'approved'}})
  })
  await page.getByRole('button',{name:'PHIEU-1',exact:true}).click()
  const dialog=page.getByRole('dialog',{name:'Phiếu nhập · PHIEU-1',exact:true})
  await dialog.getByRole('textbox').fill('Kiểm tra ghi chú')
  await page.keyboard.press('Escape')
  const confirm=page.locator('.df-confirm-dialog')
  await expect(confirm).toBeVisible();await confirm.getByRole('button',{name:'Hủy',exact:true}).click()
  await expect(dialog.getByRole('textbox')).toHaveValue('Kiểm tra ghi chú')
  await dialog.getByRole('button',{name:'Duyệt nhập',exact:true}).click()
  await expect.poll(()=>writes).toBe(1)
  await page.keyboard.press('Escape');await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('button',{name:'Đóng Phiếu nhập · PHIEU-1',exact:true})).toBeDisabled()
  release()
  await expect(dialog.getByRole('button',{name:'Ghi nhận kiểm nhận',exact:true})).toBeVisible()
  await expect(dialog.getByRole('textbox')).toHaveValue('')
  await page.keyboard.press('Escape');await expect(dialog).toHaveCount(0)
})

test('outbound nested cancellation confirmation can be dismissed and retried without locking popup',async({page})=>{
  const items=await open(page,'outbound')
  await page.route('**/api/v1/outbound-requests/stock-1/cancel',route=>route.fulfill({json:{...items[0],status:'cancelled',version:2}}))
  await page.getByRole('button',{name:'PHIEU-1',exact:true}).click()
  const dialog=page.getByRole('dialog',{name:'Phiếu xuất · PHIEU-1',exact:true})
  await dialog.getByRole('button',{name:'Hủy yêu cầu',exact:true}).click()
  await page.locator('.df-confirm-dialog').getByRole('button',{name:'Hủy',exact:true}).click()
  await expect(dialog.getByRole('button',{name:'Hủy yêu cầu',exact:true})).toBeEnabled()
  await dialog.getByRole('button',{name:'Hủy yêu cầu',exact:true}).click()
  await page.locator('.df-confirm-dialog').getByRole('button',{name:'Xác nhận',exact:true}).click()
  await expect(dialog).toContainText('Đã hủy')
  await page.keyboard.press('Escape');await expect(dialog).toHaveCount(0)
})

test('initial load error is not rendered as an empty list and retry recovers',async({page})=>{
  let fail=true
  await page.route('**/api/v1/inbound-requests',route=>fail?route.fulfill({status:503,json:{error:{message:'Không tải được phiếu kiểm thử'}}}):route.fulfill({json:documents()}))
  await login(page);await page.goto('/admin/inbounds')
  await expect(page.locator('p[role="alert"]')).toContainText('Không tải được phiếu kiểm thử')
  await expect(page.locator('.module-code-button')).toHaveCount(0)
  await page.getByRole('button',{name:'Thử lại',exact:true}).click({trial:true})
  fail=false
  // A WebSocket resync may recover between enabling the response and clicking.
  await page.evaluate(()=>document.querySelector<HTMLButtonElement>('p[role="alert"] button')?.click())
  await expect(page.getByRole('button',{name:'PHIEU-1',exact:true})).toBeVisible()
})

test('retailer receipt confirmation stays usable after declining confirmation',async({page})=>{
  const item={...documents()[0]!,status:'delivered'}
  await page.route('**/api/v1/outbound-requests',route=>route.fulfill({json:[item]}))
  await page.route('**/api/v1/outbound-requests/stock-1/confirm-receipt',route=>route.fulfill({json:{...item,status:'completed',version:2}}))
  await login(page,'retailer');await page.goto('/retailer/outbounds?request=stock-1')
  const dialog=page.getByRole('dialog',{name:'Phiếu xuất · PHIEU-1',exact:true})
  await expect(dialog.getByRole('button',{name:'Duyệt & giữ hàng',exact:true})).toHaveCount(0)
  await dialog.getByRole('button',{name:'Xác nhận đã nhận hàng',exact:true}).click()
  await page.locator('.df-confirm-dialog').getByRole('button',{name:'Hủy',exact:true}).click()
  await expect(dialog.getByRole('button',{name:'Xác nhận đã nhận hàng',exact:true})).toBeEnabled()
  await dialog.getByRole('button',{name:'Xác nhận đã nhận hàng',exact:true}).click()
  await page.locator('.df-confirm-dialog').getByRole('button',{name:'Xác nhận',exact:true}).click()
  await expect(dialog).toContainText('Hoàn thành')
  await page.keyboard.press('Escape');await expect(dialog).toHaveCount(0)
  await expect(page).not.toHaveURL(/request=/)
})
