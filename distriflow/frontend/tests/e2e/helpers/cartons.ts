import { expect, type Page } from '@playwright/test'

// Tests still scan one code per real API command; never bypass the scan guard.
export async function scanDocumentCartons(page: Page, kind: 'inbound' | 'outbound', id: string) {
  const me = await (await page.request.get('/api/v1/auth/me')).json()
  let doc = await (await page.request.get(`/api/v1/${kind}-requests/${id}/detail`)).json()
  const list: { code: string; scanned: boolean }[] = []
  for (let offset = 0; ; offset += 100) {
    const response = await page.request.get(`/api/v1/${kind}-requests/${id}/cartons?offset=${offset}&limit=100`)
    expect(response.ok()).toBe(true)
    const data = await response.json()
    list.push(...data.items)
    if (offset + 100 >= data.total) break
  }
  for (const item of list.filter(item => !item.scanned)) {
    const response = await page.request.post(`/api/v1/${kind}-requests/${id}/scan-carton`, {
      headers: { 'X-CSRF-Token': me.csrfToken, 'Idempotency-Key': crypto.randomUUID() },
      data: { version: doc.version, code: item.code },
    })
    expect(response.ok(), await response.text()).toBe(true)
    doc = await response.json()
  }
  return doc
}
