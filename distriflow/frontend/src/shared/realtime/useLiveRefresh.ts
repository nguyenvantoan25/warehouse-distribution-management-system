import { onScopeDispose } from 'vue'
import { confirmation } from '../feedback/confirm'
import { liveState, subscribeChanges, type Topic } from './client'

/** Coalesce invalidations; defer reads while a command/form is active. Never remount the page. */
export function useLiveRefresh(topics: Topic[], refresh: () => Promise<unknown>, blocked: () => boolean = () => false) {
  let pending = false, running = false, disposed = false, counted = false
  function count(value: boolean) {
    if (value !== counted) { liveState.pending += value ? 1 : -1; counted = value }
  }
  async function flush() {
    if (!pending || running || disposed || document.hidden) return
    if (confirmation.value || liveState.writing || blocked()) { count(true); return }
    pending = false; running = true; count(false)
    try { await refresh() }
    catch { pending = true } // Retain the invalidation for a retry; the API wrapper owns error feedback.
    finally { running = false }
  }
  const unsubscribe = subscribeChanges(changed => {
    if (topics.some(topic => changed.includes(topic))) { pending = true; void flush() }
  })
  const timer = setInterval(() => { void flush() }, 1000)
  onScopeDispose(() => { disposed = true; unsubscribe(); clearInterval(timer); count(false) })
}
