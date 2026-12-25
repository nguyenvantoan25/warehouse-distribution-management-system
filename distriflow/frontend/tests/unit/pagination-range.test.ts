import { describe, expect, it } from 'vitest'
import { paginationRange } from '../../src/shared/composables/paginationRange'

describe('bounded pagination links', () => {
  it('shows all small page sets and treats empty as one page', () => {
    expect(paginationRange(1, 0)).toEqual([1])
    expect(paginationRange(3, 5)).toEqual([1, 2, 3, 4, 5])
  })
  it('keeps the start, middle and end available', () => {
    expect(paginationRange(1, 1000)).toEqual([1, 2, 3, 4, 5, null, 1000])
    expect(paginationRange(500, 1000)).toEqual([1, null, 499, 500, 501, null, 1000])
    expect(paginationRange(1000, 1000)).toEqual([1, null, 996, 997, 998, 999, 1000])
  })
  it('clamps links to valid pages', () => {
    expect(paginationRange(-1, 8)).toEqual(paginationRange(1, 8))
    expect(paginationRange(99, 8)).toEqual(paginationRange(8, 8))
  })
  it('never duplicates or renders an unbounded number of links', () => {
    for (const count of [1, 2, 7, 8, 9, 30, 1000, 100000]) {
      for (const current of [1, 4, 5, Math.ceil(count / 2), count - 3, count]) {
        const range = paginationRange(current, count)
        const numbers = range.filter((n): n is number => n !== null)
        expect(range.length).toBeLessThanOrEqual(7)
        expect(new Set(numbers).size).toBe(numbers.length)
        expect(numbers.every(n => n >= 1 && n <= count)).toBe(true)
        expect(numbers).toContain(Math.max(1, Math.min(current, count)))
        expect(numbers).toEqual([...numbers].sort((a, b) => a - b))
      }
    }
  })
})
