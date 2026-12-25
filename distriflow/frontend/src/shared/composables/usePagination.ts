import { computed, ref, toValue, watch, type MaybeRefOrGetter, type WatchSource } from 'vue'

/** Paginate an already permission-scoped, filtered array without changing API contracts. */
export function usePagination<T>(source: MaybeRefOrGetter<readonly T[]>, resetKey?: WatchSource<unknown>) {
  const page = ref(1)
  const pageSize = ref(10)
  const total = computed(() => toValue(source).length)
  const pageCount = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))
  const currentPage = computed(() => Math.min(Math.max(1, page.value), pageCount.value))
  const items = computed(() => toValue(source).slice((currentPage.value - 1) * pageSize.value, currentPage.value * pageSize.value))
  watch(pageSize, () => { page.value = 1 }, { flush: 'sync' })
  watch(pageCount, count => { page.value = Math.min(Math.max(1, page.value), count) }, { flush: 'sync' })
  if (resetKey) watch(resetKey, () => { page.value = 1 }, { flush: 'sync' })
  return { page, pageSize, total, pageCount, currentPage, items }
}
