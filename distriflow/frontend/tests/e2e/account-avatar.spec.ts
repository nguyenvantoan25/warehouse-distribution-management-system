import { test, expect, type Page } from '@playwright/test'
import { resolve } from 'node:path'
import { mkdirSync } from 'node:fs'

async function login(page:Page) {
  await page.goto('/login')
  await page.getByLabel('Tên đăng nhập',{exact:true}).fill('e2e-admin')
  await page.getByLabel('Mật khẩu',{exact:true}).fill('e2e-only-password-29')
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click()
  await expect(page).not.toHaveURL(/\/login$/)
}
async function open(page:Page) {
  await page.getByLabel('Menu tài khoản',{exact:true}).click()
  await page.getByRole('button',{name:'Thông tin tài khoản',exact:true}).click()
  const dialog=page.getByRole('dialog',{name:'Thông tin tài khoản của tôi',exact:true})
  await expect(dialog).toBeVisible();return dialog
}
async function image(page:Page) {
  const png=await page.evaluate(()=>{
    const canvas=document.createElement('canvas');canvas.width=320;canvas.height=200
    const c=canvas.getContext('2d')!;c.fillStyle='#087f8c';c.fillRect(0,0,320,200);c.fillStyle='#f59e0b';c.fillRect(120,60,80,80)
    return canvas.toDataURL('image/png').split(',')[1]!
  })
  return {name:'avatar-test.png',mimeType:'image/png',buffer:Buffer.from(png,'base64')}
}

test('admin can preview, persist and remove own avatar across reload without changing account',async({page})=>{
  await login(page)
  const before=await (await page.request.get('/api/v1/auth/me')).json()
  let dialog=await open(page)
  await dialog.getByLabel('Chọn tệp ảnh đại diện',{exact:true}).setInputFiles(await image(page))
  await expect(dialog.getByAltText('Ảnh đại diện xem trước')).toBeVisible()
  const dir=resolve(process.cwd(),'../../docs/screenshots/account-avatar');mkdirSync(dir,{recursive:true})
  for(const width of [1440,1024,390,360]) {
    await page.setViewportSize({width,height:900})
    await expect(dialog.getByRole('button',{name:'Lưu ảnh đại diện',exact:true})).toBeInViewport()
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
    await page.screenshot({path:resolve(dir,`profile-${width}.png`)})
  }
  const saved=page.waitForResponse(r=>r.url().endsWith('/auth/avatar')&&r.request().method()==='POST')
  await dialog.getByRole('button',{name:'Lưu ảnh đại diện',exact:true}).click()
  expect((await saved).status()).toBe(200)
  await expect(dialog).toHaveCount(0)
  await expect(page.locator('.ops-avatar img')).toBeVisible()
  await page.reload()
  const avatar=page.locator('.ops-avatar img');await expect(avatar).toBeVisible()
  await expect.poll(()=>avatar.evaluate((img:HTMLImageElement)=>img.naturalWidth)).toBe(256)
  const after=await (await page.request.get('/api/v1/auth/me')).json()
  expect(after.id).toBe(before.id);expect(after.role).toBe(before.role);expect(after.username).toBe(before.username)
  dialog=await open(page)
  await dialog.getByRole('button',{name:'Xóa ảnh đại diện',exact:true}).click()
  await dialog.getByRole('button',{name:'Lưu ảnh đại diện',exact:true}).click()
  await expect(dialog).toHaveCount(0);await page.reload()
  await expect(page.locator('.ops-avatar img')).toHaveCount(0)
})

test('invalid uploads do not replace existing preview; uncertain save retries the same pixels and key',async({page})=>{
  await login(page);const dialog=await open(page)
  const file=dialog.getByLabel('Chọn tệp ảnh đại diện',{exact:true})
  await file.setInputFiles({name:'bad.svg',mimeType:'image/svg+xml',buffer:Buffer.from('<svg/>')})
  await expect(dialog.getByRole('alert')).toContainText('PNG, JPG hoặc WebP')
  await expect(dialog.getByRole('button',{name:'Lưu ảnh đại diện',exact:true})).toBeDisabled()
  await file.setInputFiles(await image(page))
  const requests:{key:string|undefined;body:string|null}[]=[]
  await page.route('**/api/v1/auth/avatar',async route=>{
    if(route.request().method()!=='POST')return route.continue()
    requests.push({key:route.request().headers()['idempotency-key'],body:route.request().postData()})
    if(requests.length===1){await route.fetch();return route.fulfill({status:503,json:{error:{message:'Mất phản hồi kiểm thử'}}})}
    return route.continue()
  })
  await dialog.getByRole('button',{name:'Lưu ảnh đại diện',exact:true}).click()
  await expect(dialog.getByRole('alert')).toContainText('Chưa xác minh')
  await expect(dialog.getByRole('button',{name:'Chọn ảnh',exact:true})).toBeDisabled()
  await dialog.getByRole('button',{name:'Thử lại cùng ảnh',exact:true}).click()
  await expect(dialog).toHaveCount(0)
  expect(requests).toHaveLength(2);expect(requests[0]).toEqual(requests[1])
  await expect(page.locator('.ops-avatar img')).toBeVisible()
})
