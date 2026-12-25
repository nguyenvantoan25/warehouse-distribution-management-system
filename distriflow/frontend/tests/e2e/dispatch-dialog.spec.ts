import { test, expect, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import type { Task } from '../../src/shared/types/domain'
import { scanDocumentCartons } from './helpers/cartons'

// Browser-only fixtures used for crowded layout/error cases; no live database writes.
function fixtures(): Task[] {
  return Array.from({length:24},(_,i)=>({id:`dispatch-${i+1}`,code:`BG-TEST-${i+1}`,warehouseName:'Kho kiểm thử',destinationName:'Đại lý kiểm thử',packages:['QR1','QR2'],status:'ready_for_handover',shipperId:'',shipperName:'',shipperAccepted:false,arrivedAtWarehouse:false,scannedCodes:[],version:1}))
}
async function mockReads(page:Page,tasks:Task[]) {
  await page.route('**/api/v1/pickup-tasks',route=>route.fulfill({json:tasks}))
  await page.route('**/api/v1/pickup-tasks/*',route=>{
    if(route.request().method()!=='GET')return route.continue()
    const task=tasks.find(task=>route.request().url().endsWith('/'+task.id))
    return task ? route.fulfill({json:task}) : route.fulfill({status:404,json:{error:{message:'Không có phiếu'}}})
  })
  await page.route('**/api/v1/shippers',route=>route.fulfill({json:[{id:'e2e-shipper',name:'Nguyễn Minh'},{id:'e2e-unassigned-shipper',name:'Trần An'}]}))
}
async function login(page:Page,role='admin') {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập',{exact:true}).fill(`e2e-${role}`)
  await page.getByLabel('Mật khẩu',{exact:true}).fill('e2e-only-password-29')
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click()
  await expect(page).not.toHaveURL(/\/login$/)
}
async function open(page:Page,tasks:Task[]) { await mockReads(page,tasks); await login(page); await page.goto('/admin/dispatch'); await expect(page.locator('.dispatch-list')).toBeVisible() }
const dialog=(page:Page)=>page.getByRole('dialog',{name:'Phân bổ shipper',exact:true})

test('dispatch uses a full-width list, in-row popup and visible multi-selection action without page scrolling',async({page})=>{
  await open(page,fixtures())
  await expect(page.locator('.ops-dispatch-side')).toHaveCount(0)
  await expect(dialog(page)).toHaveCount(0)
  const button=page.getByRole('button',{name:'Phân bổ BG-TEST-1',exact:true})
  await button.click()
  await expect(dialog(page)).toContainText('BG-TEST-1')
  await expect(dialog(page).getByRole('button',{name:'Xác nhận phân bổ',exact:true})).toBeDisabled()
  await page.keyboard.press('Escape')
  await expect(dialog(page)).toHaveCount(0)
  await expect(button).toBeFocused()
  await page.getByRole('checkbox',{name:'Chọn tất cả trên trang',exact:true}).check()
  await expect(page.locator('.dispatch-selection b')).toHaveText('10')
  await page.getByRole('button',{name:'Trang tiếp theo phiếu phân bổ',exact:true}).click()
  await page.getByRole('checkbox',{name:'Chọn BG-TEST-11',exact:true}).check()
  await expect(page.locator('.dispatch-selection b')).toHaveText('11')
  await expect(page.getByRole('button',{name:'Phân bổ 11 phiếu',exact:true})).toBeInViewport()
  await page.getByRole('button',{name:'Phân bổ 11 phiếu',exact:true}).click()
  await expect(dialog(page).locator('.assignment-row')).toHaveCount(11)
  const screenshots=resolve(process.cwd(),'../../docs/screenshots/dispatch-dialog');mkdirSync(screenshots,{recursive:true})
  for(const width of [1440,1024,390,360]) {
    await page.setViewportSize({width,height:900})
    await expect(dialog(page)).toBeInViewport()
    const box=await dialog(page).boundingBox();expect(box!.width).toBeLessThan(width)
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
    await page.screenshot({path:resolve(screenshots,`popup-${width}.png`),fullPage:true})
  }
  await page.keyboard.press('Escape')
  await expect(page.locator('.dispatch-selection b')).toHaveText('11')
  await page.setViewportSize({width:1440,height:1000})
  await page.screenshot({path:resolve(screenshots,'dispatch-desktop.png'),fullPage:true})
})

test('partial assignment keeps failed selections and prevents changing accepted or arrived tasks',async({page})=>{
  const tasks=fixtures()
  tasks[2]!.shipperAccepted=true;tasks[2]!.shipperId='e2e-shipper';tasks[2]!.shipperName='Nguyễn Minh'
  tasks[3]!.arrivedAtWarehouse=true;tasks[3]!.shipperId='e2e-shipper';tasks[3]!.shipperName='Nguyễn Minh'
  await open(page,tasks)
  await expect(page.getByRole('checkbox',{name:'Chọn BG-TEST-3',exact:true})).toHaveCount(0)
  await page.getByRole('button',{name:/Đã phân công/}).click()
  await expect(page.getByRole('button',{name:'Đổi shipper BG-TEST-3',exact:true})).toBeDisabled()
  await expect(page.getByRole('button',{name:'Đổi shipper BG-TEST-4',exact:true})).toBeDisabled()
  await page.getByRole('button',{name:/Có thể phân bổ/}).click()
  await page.getByRole('checkbox',{name:'Chọn BG-TEST-1',exact:true}).check()
  await page.getByRole('checkbox',{name:'Chọn BG-TEST-2',exact:true}).check()
  await page.route('**/api/v1/pickup-tasks/*/assign',route=>{
    if(route.request().url().includes('/dispatch-2/'))return route.fulfill({status:409,json:{error:{message:'Phiếu đã được người khác cập nhật'}}})
    const body=route.request().postDataJSON();Object.assign(tasks[0]!,{version:2,shipperId:body.shipper_id,shipperName:'Nguyễn Minh'})
    return route.fulfill({json:tasks[0]})
  })
  await page.getByRole('button',{name:'Phân bổ đã chọn',exact:true}).click()
  await dialog(page).getByLabel(/Shipper nhận hàng/).selectOption('e2e-shipper')
  await dialog(page).getByRole('button',{name:'Xác nhận phân bổ',exact:true}).click()
  await expect(dialog(page).getByRole('status')).toContainText('1 / 2')
  await expect(dialog(page).getByRole('alert')).toContainText('người khác cập nhật')
  await dialog(page).getByRole('button',{name:'Đóng Phân bổ shipper',exact:true}).click()
  await expect(page.locator('.dispatch-selection b')).toHaveText('1')
  await expect(page.getByRole('checkbox',{name:'Chọn BG-TEST-2',exact:true})).toBeChecked()
  await expect(page.getByRole('checkbox',{name:'Chọn BG-TEST-1',exact:true})).not.toBeChecked()
})

test('uncertain assignment retries the same version, shipper and idempotency key',async({page})=>{
  const tasks=fixtures();await open(page,tasks)
  const attempts:{body:unknown;key:string|undefined}[]=[]
  await page.route('**/api/v1/pickup-tasks/*/assign',route=>{
    attempts.push({body:route.request().postDataJSON(),key:route.request().headers()['idempotency-key']})
    if(attempts.length===1)return route.fulfill({status:503,json:{error:{message:'Phản hồi bị gián đoạn'}}})
    Object.assign(tasks[0]!,{shipperId:'e2e-shipper',shipperName:'Nguyễn Minh',version:2})
    return route.fulfill({json:tasks[0]})
  })
  await page.getByRole('button',{name:'Phân bổ BG-TEST-1',exact:true}).click()
  await dialog(page).getByLabel(/Shipper nhận hàng/).selectOption('e2e-shipper')
  await dialog(page).getByRole('button',{name:'Xác nhận phân bổ',exact:true}).click()
  await expect(dialog(page).getByRole('alert')).toContainText('Chưa xác định kết quả')
  await expect(dialog(page).getByLabel(/Shipper nhận hàng/)).toBeDisabled()
  await dialog(page).getByRole('button',{name:'Thử lại phiếu chưa rõ kết quả',exact:true}).click()
  await expect(dialog(page)).toHaveCount(0)
  expect(attempts).toHaveLength(2);expect(attempts[0]).toEqual(attempts[1]);expect(attempts[0]!.key).toBeTruthy()
})

test('readback verifies a committed assignment after lost response and close is blocked while saving',async({page})=>{
  const tasks=fixtures();await open(page,tasks)
  let release:()=>void=()=>{};let writes=0
  await page.route('**/api/v1/pickup-tasks/*/assign',async route=>{
    writes++;await new Promise<void>(resolve=>{release=resolve})
    Object.assign(tasks[0]!,{shipperId:'e2e-shipper',shipperName:'Nguyễn Minh',version:2})
    await route.abort()
  })
  await page.getByRole('button',{name:'Phân bổ BG-TEST-1',exact:true}).click()
  await dialog(page).getByLabel(/Shipper nhận hàng/).selectOption('e2e-shipper')
  await dialog(page).getByRole('button',{name:'Xác nhận phân bổ',exact:true}).click()
  await expect(dialog(page).getByRole('button',{name:'Đóng Phân bổ shipper',exact:true})).toBeDisabled()
  await page.keyboard.press('Escape');await expect(dialog(page)).toBeVisible()
  await expect.poll(()=>writes).toBe(1);release()
  await expect(dialog(page).getByRole('alert')).toContainText('Chưa xác định kết quả')
  await dialog(page).getByRole('button',{name:'Đọc lại trạng thái',exact:true}).click()
  await expect(dialog(page)).toHaveCount(0)
  expect(writes).toBe(1)
  await expect(page.getByRole('status').filter({hasText:'Đã ghi nhận 1 phiếu phân bổ'})).toBeVisible()
})

test('real prepared document is assigned through popup and persists after reload',async({page,browser,baseURL})=>{
  await login(page)
  async function post(target:Page,path:string,data:unknown) {
    const me=await(await target.request.get('/api/v1/auth/me')).json()
    const r=await target.request.post('/api/v1'+path,{data,headers:{'X-CSRF-Token':me.csrfToken,'Idempotency-Key':crypto.randomUUID()}})
    expect(r.ok(),await r.text()).toBe(true);return r.json()
  }
  await post(page,'/inventory/rack-map/initialize',{warehouse_id:'e2e-wh',total_positions:10000})
  const supplierContext=await browser.newContext({baseURL});const supplier=await supplierContext.newPage()
  try {
    await login(supplier,'supplier')
    let inbound=await post(supplier,'/inbound-requests/from-supplier',{lines:[{sku_id:'e2e-sku',quantity:2}]})
    inbound=await post(page,`/inbound-requests/${inbound.id}/review`,{version:inbound.version,accepted:true,note:''})
    inbound=await scanDocumentCartons(page,'inbound',inbound.id)
    inbound=await post(page,`/inbound-requests/${inbound.id}/receive`,{version:inbound.version,lines:inbound.lines.map((l:{id:string;quantity:number})=>({line_id:l.id,good:l.quantity,quarantined:0})),note:''})
    await post(page,`/inbound-requests/${inbound.id}/putaway`,{version:inbound.version})
    const retailerContext=await browser.newContext({baseURL});const retailer=await retailerContext.newPage()
    try {
      await login(retailer,'retailer')
      let outbound=await post(retailer,'/outbound-requests',{owner_id:'e2e-owner',warehouse_id:'e2e-wh',shipper_mode:'DISTRIFLOW',shipper_id:'',lines:[{sku_id:'e2e-sku',quantity:2}]})
      outbound=await post(page,`/outbound-requests/${outbound.id}/approve`,{version:outbound.version})
      outbound=await scanDocumentCartons(page,'outbound',outbound.id)
      outbound=await post(page,`/outbound-requests/${outbound.id}/pick`,{version:outbound.version})
      outbound=await post(page,`/outbound-requests/${outbound.id}/pack`,{version:outbound.version,package_count:2})
      const task=await(await page.request.get(`/api/v1/pickup-tasks/${outbound.taskId}`)).json()
      const stockBefore=await(await page.request.get('/api/v1/inventory/balances')).json()
      await page.goto('/admin/dispatch')
      await page.getByRole('button',{name:`Phân bổ ${task.code}`,exact:true}).click()
      await dialog(page).getByLabel(/Shipper nhận hàng/).selectOption('e2e-shipper')
      await dialog(page).getByRole('button',{name:'Xác nhận phân bổ',exact:true}).click()
      await expect(dialog(page)).toHaveCount(0)
      await page.reload()
      const assigned=await(await page.request.get(`/api/v1/pickup-tasks/${task.id}`)).json()
      expect(assigned.shipperId).toBe('e2e-shipper');expect(assigned.version).toBe(task.version+1)
      expect(await(await page.request.get('/api/v1/inventory/balances')).json()).toEqual(stockBefore)
    } finally {await retailerContext.close()}
  } finally {await supplierContext.close()}
})
