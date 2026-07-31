import { describe, expect, it } from 'vitest'
import { applicationDeadlineMeta, formatDate, formatShortDate, normalizeDate } from '../../utils/date'
import { selectSidebarQuote, sidebarQuotes } from '../../data/quotes'

describe('date utilities', () => {
  it('normalizes empty placeholders and invalid dates', () => {
    for (const value of [null, undefined, '', '  ', 'NaN', 'nan', 'None', 'null', 'Invalid Date', '2026-02-30']) {
      expect(normalizeDate(value)).toBeNull()
      expect(formatDate(value)).toBe('未确认')
      expect(formatShortDate(value)).toBe('未确认')
    }
  })

  it('formats valid ISO dates and unknown deadlines consistently', () => {
    expect(formatDate('2026-08-09T10:20:30')).toBe('2026-08-09')
    expect(formatShortDate('2026-08-09')).toBe('8月9日')
    expect(applicationDeadlineMeta('NaN').text).toBe('未确认')
  })
})

describe('sidebar quotes', () => {
  it('keeps the selected quote stable in one session', () => {
    const values = new Map()
    const storage = { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) }
    const first = selectSidebarQuote(storage, () => 0.62)
    const second = selectSidebarQuote(storage, () => 0.01)
    expect(second).toEqual(first)
  })

  it('stores no source metadata for modern quotes', () => {
    expect(sidebarQuotes.slice(5)).toHaveLength(5)
    expect(sidebarQuotes.slice(5).every((quote) => Object.keys(quote).join(',') === 'text')).toBe(true)
  })
})
