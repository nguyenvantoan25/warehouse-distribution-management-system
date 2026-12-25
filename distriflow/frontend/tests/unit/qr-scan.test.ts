import { describe, expect, it } from 'vitest'
import QRCode from 'qrcode'
import jsQR from 'jsqr'
import { canScanTask, scanIssue, cameraError } from '../../src/features/shipper/scan-rules'
import type { Task } from '../../src/shared/types/domain'
const task = (): Task => ({ id: 'task', code: 'BG-TEST', warehouseName: 'Kho kiểm thử', packages: ['PKG-001', 'PKG-002'], status: 'ready_for_handover', shipperAccepted: true, arrivedAtWarehouse: true, scannedCodes: [], version: 3, shipperId: 'shipper', shipperName: 'Shipper kiểm thử' })

describe('package scan rules', () => {
  it('requires accepted current ready task and warehouse arrival', () => {
    expect(canScanTask(null)).toBe(false)
    expect(canScanTask({ ...task(), shipperAccepted: false })).toBe(false)
    expect(canScanTask({ ...task(), arrivedAtWarehouse: false })).toBe(false)
    expect(canScanTask({ ...task(), status: 'pending_confirmations' })).toBe(false)
    expect(canScanTask(task())).toBe(true)
  })
  it('accepts exact package codes without changing their case or treating QR as a URL', () => {
    expect(scanIssue(' PKG-001\n', task())).toBe('')
    expect(scanIssue('pkg-001', task())).toContain('không thuộc')
    expect(scanIssue('https://example.com/PKG-001', task())).toContain('không thuộc')
    expect(scanIssue('<script>alert(1)</script>', task())).toContain('không thuộc')
  })
  it('rejects duplicate and invalid codes without altering counts', () => {
    const value = task(); value.scannedCodes = ['PKG-001']
    expect(scanIssue('PKG-001', value)).toContain('Tiến độ không thay đổi')
    expect(scanIssue('PKG-002', value)).toBe('')
    for (const code of ['', 'x'.repeat(81), 'PKG-\u0000001']) expect(scanIssue(code, value)).toContain('không hợp lệ')
    expect(value.scannedCodes).toEqual(['PKG-001'])
  })
  it('provides usable permission, missing-device and busy-device errors', () => {
    expect(cameraError({ name: 'NotAllowedError' })).toContain('quyền camera')
    expect(cameraError({ name: 'NotFoundError' })).toContain('Không tìm thấy')
    expect(cameraError({ name: 'NotReadableError' })).toContain('đang bận')
    expect(cameraError(new Error('internal'))).not.toContain('internal')
  })
})

describe('printed QR payload matches scanner', () => {
  it.each(['BG-20261208-ABC-K001', 'X'.repeat(80)])('decodes the generated QR back into its exact raw code', code => {
    const qr = QRCode.create(code, { errorCorrectionLevel: 'M' })
    const scale = 6, margin = 4, width = (qr.modules.size + margin * 2) * scale
    const pixels = new Uint8ClampedArray(width * width * 4)
    for (let y = 0; y < width; y++) for (let x = 0; x < width; x++) {
      const col = Math.floor(x / scale) - margin, row = Math.floor(y / scale) - margin
      const black = col >= 0 && row >= 0 && col < qr.modules.size && row < qr.modules.size && qr.modules.get(row, col)
      const index = (y * width + x) * 4
      pixels[index] = pixels[index + 1] = pixels[index + 2] = black ? 0 : 255; pixels[index + 3] = 255
    }
    expect(jsQR(pixels, width, width)?.data).toBe(code)
  })
})
