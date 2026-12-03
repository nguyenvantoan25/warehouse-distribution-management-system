import { shallowRef } from 'vue'
export const confirmation = shallowRef<{ message: string; title: string } | null>(null)
let resolveResult: ((value: boolean) => void) | undefined
export function confirmAction(message: string, title = 'Xác nhận thao tác'): Promise<boolean> {
  if (confirmation.value) return Promise.resolve(false)
  confirmation.value = { message, title }
  return new Promise(resolve => { resolveResult = resolve })
}
export function finishConfirmation(accepted: boolean) {
  const resolve = resolveResult
  resolveResult = undefined; confirmation.value = null; resolve?.(accepted)
}
