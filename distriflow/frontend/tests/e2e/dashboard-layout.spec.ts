import { test, expect } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import type { DashboardData } from '../../src/features/dashboard/api'
import type { HandoverStatus } from '../../src/shared/types/domain'

// Browser-only layout fixture; never seeds or changes the application database.
function fixture(): DashboardData {
  const statuses: HandoverStatus[] = ['ready_for_handover','pending_confirmations','handed_over','destination_arrived','delivered','completed']
  return {
    dataSource: { storage: 'browser-fixture', generatedAt: '2026-12-13T10:30:00Z', scope: 'Kho kiểm thử' }, readyHandover: 4,
    flow: Array.from({length:30},(_,i)=>({date:`2026-11-${String(i+1).padStart(2,'0')}`,quantity:i%4===0 ? 18 : i%3===0 ? 9 : 0})),
    tasks: Array.from({length:24},(_,i)=>({id:`dash-${i}`,code:`BG-TEST-${i+1}`,warehouseName:'Kho kiểm thử',packages:Array.from({length:4},(_,n)=>`QR-${i}-${n}`),status:statuses[i%6]!,shipperAccepted:i%12!==0,shipperId:i===0?'':'e2e-shipper',shipperName:'Shipper kiểm thử',scannedCodes:[],arrivedAtWarehouse:false,version:1})),
  }
}
async function login(page: import('@playwright/test').Page) {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập',{exact:true}).fill('e2e-admin')
  await page.getByLabel('Mật khẩu',{exact:true}).fill('e2e-only-password-29')
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click()
  await expect(page).toHaveURL(/\/admin\/dashboard$/)
}

test('dashboard prioritizes actionable work, has aligned responsive panels and working status links', async ({page})=>{
  const errors:string[]=[]; page.on('pageerror',error=>errors.push(error.message))
  await page.route('**/api/v1/dashboard',route=>route.fulfill({json:fixture()}))
  await login(page)
  await expect(page.locator('.dashboard-kpi')).toHaveCount(4)
  await expect(page.getByRole('region',{name:'Công việc tại kho',exact:true})).toBeVisible()
  await expect(page.locator('.queue-count')).toHaveText('8')
  await expect(page.locator('.queue-item')).toHaveCount(5)
  await expect(page.locator('.queue-item').first()).toContainText('Kiểm tra xác nhận hai bên')
  await expect(page.locator('.status-row')).toHaveCount(6)
  await expect(page.locator('.dashboard-kpi strong')).toHaveText(['4','4','4','4'])
  const queue = await page.locator('.work-queue').boundingBox()
  const chart = await page.locator('.dashboard-flow').boundingBox()
  expect(queue!.y).toBeLessThan(chart!.y)
  const screenshots=resolve(process.cwd(),'../../docs/screenshots/dashboard-redesign')
  mkdirSync(screenshots,{recursive:true})
  for(const width of [1440,1024,390,360]) {
    await page.setViewportSize({width,height:1000})
    if(width<768) await expect(page.locator('.ops-sidebar')).toHaveCSS('transform','matrix(1, 0, 0, 1, -248, 0)')
    await page.evaluate(()=>document.fonts.ready)
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
    await page.screenshot({path:resolve(screenshots,`dashboard-${width}.png`),fullPage:true})
  }
  await page.locator('.dashboard-kpi').nth(1).click()
  await expect(page).toHaveURL(/status=pending_confirmations/)
  await expect(page.locator('.ops-list-filters select')).toHaveValue('pending_confirmations')
  expect(errors).toEqual([])
})

test('dashboard uses one snapshot on refresh and retains a clearly marked last good snapshot on failure', async({page})=>{
  let fail=false; let calls=0; let pickupCalls=0
  page.on('request',r=>{if(new URL(r.url()).pathname==='/api/v1/pickup-tasks')pickupCalls++})
  await page.route('**/api/v1/dashboard',route=>{
    calls++
    return fail ? route.fulfill({status:503,json:{error:{message:'Không tải được tổng quan kiểm thử'}}}) : route.fulfill({json:fixture()})
  })
  await login(page)
  await expect(page.locator('.dashboard-kpi')).toHaveCount(4)
  await expect(page.getByRole('button',{name:'Thông báo thao tác',exact:true})).toHaveAttribute('title','Đồng bộ trực tiếp đang kết nối')
  await expect(page.locator('.dashboard')).toHaveAttribute('aria-busy','false')
  const before=calls
  const pickupBefore=pickupCalls
  await page.getByRole('button',{name:'Làm mới',exact:true}).click()
  await expect.poll(()=>calls).toBe(before+1)
  await expect(page.locator('.dashboard')).toHaveAttribute('aria-busy','false')
  expect(pickupCalls).toBe(pickupBefore)
  fail=true
  await page.getByRole('button',{name:'Làm mới',exact:true}).click()
  await expect(page.locator('.dashboard-error')).toContainText('lần tải thành công gần nhất')
  await expect(page.locator('.dashboard-kpi strong')).toHaveText(['4','4','4','4'])
  fail=false
  await page.locator('.dashboard-error').getByRole('button',{name:'Thử lại',exact:true}).click()
  await expect(page.locator('.dashboard-error')).toHaveCount(0)
})

test('dashboard distinguishes empty data from a failed initial load', async({page})=>{
  await page.route('**/api/v1/dashboard',route=>route.fulfill({status:503,json:{error:{message:'Lỗi tải kiểm thử'}}}))
  await login(page)
  await expect(page.locator('.dashboard-error')).toContainText('Lỗi tải kiểm thử')
  await expect(page.locator('.dashboard-kpi')).toHaveCount(0)
  await page.route('**/api/v1/dashboard',route=>route.fulfill({json:{...fixture(),tasks:[],flow:[]}}))
  await page.locator('.dashboard-error').getByRole('button',{name:'Thử lại',exact:true}).click()
  await expect(page.locator('.dashboard-kpi strong')).toHaveText(['0','0','0','0'])
  await expect(page.locator('.queue-empty')).toContainText('Không có phiếu chờ xử lý')
  await expect(page.locator('.dashboard-empty')).toContainText('Chưa có phiếu bàn giao')
})

test('dashboard displays counts from the real scoped API without browser fixtures', async({page})=>{
  await login(page)
  await expect(page.locator('.dashboard')).toHaveAttribute('aria-busy','false')
  const response=await page.request.get('/api/v1/dashboard')
  expect(response.ok()).toBe(true)
  const data:DashboardData=await response.json()
  const counts=['ready_for_handover','pending_confirmations','delivered','completed'].map(status=>data.tasks.filter(task=>task.status===status).length.toLocaleString('vi-VN'))
  await expect(page.locator('.dashboard-kpi strong')).toHaveText(counts)
  const queue=data.tasks.filter(task=>['ready_for_handover','pending_confirmations'].includes(task.status))
  await expect(page.locator('.queue-count')).toHaveText(queue.length.toLocaleString('vi-VN'))
  const expectedFlow=data.flow.reduce((sum,day)=>sum+day.quantity,0).toLocaleString('vi-VN')
  await expect(page.locator('.flow-total b')).toHaveText(expectedFlow)
})
