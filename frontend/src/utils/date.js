const EMPTY_DATE_VALUES = new Set(['', 'nan', 'none', 'null', 'undefined', 'invalid date', '暂无', '待确认', '未确认'])

export function normalizeDate(value) {
  if (value === null || value === undefined) return null
  const text = String(value).trim()
  if (EMPTY_DATE_VALUES.has(text.toLowerCase())) return null

  const datePart = text.match(/^(\d{4})-(\d{2})-(\d{2})/)?.[0]
  if (!datePart) return null
  const [year, month, day] = datePart.split('-').map(Number)
  const parsed = new Date(year, month - 1, day)
  if (Number.isNaN(parsed.getTime()) || parsed.getFullYear() !== year || parsed.getMonth() !== month - 1 || parsed.getDate() !== day) return null
  return { text: datePart, date: parsed, year, month, day }
}

export function formatDate(value) {
  return normalizeDate(value)?.text || '未确认'
}

export function formatShortDate(value) {
  const parsed = normalizeDate(value)
  return parsed ? `${parsed.month}月${parsed.day}日` : '未确认'
}

export function formatDateTime(value) {
  if (value === null || value === undefined) return '未确认'
  const text = String(value).trim()
  if (!text || EMPTY_DATE_VALUES.has(text.toLowerCase())) return '未确认'
  const timestamp = new Date(text).getTime()
  return Number.isNaN(timestamp) ? '未确认' : text.replace('T', ' ').slice(0, 19)
}

export function daysUntil(value, today = new Date()) {
  const parsed = normalizeDate(value)
  if (!parsed) return null
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  return Math.round((parsed.date - start) / 86400000)
}

export function noticeDeadlineMeta(value, today = new Date()) {
  const parsed = normalizeDate(value)
  if (!parsed) return { label: '未确认', tone: 'unknown', month: '未确认' }
  const days = daysUntil(value, today)
  const month = `${parsed.month}月${parsed.day}日`
  if (days < 0) return { label: `已截止 ${Math.abs(days)} 天`, tone: 'expired', month }
  if (days === 0) return { label: '今日截止', tone: 'danger', month }
  if (days <= 3) return { label: `仅剩 ${days} 天`, tone: 'danger', month }
  if (days <= 7) return { label: `还剩 ${days} 天`, tone: 'warning', month }
  return { label: `还剩 ${days} 天`, tone: 'normal', month }
}

export function applicationDeadlineMeta(value, today = new Date()) {
  const parsed = normalizeDate(value)
  if (!parsed) return { text: '未确认', tone: 'unknown' }
  const days = daysUntil(value, today)
  if (days < 0) return { text: `已逾期 ${Math.abs(days)} 天`, tone: 'danger' }
  if (days === 0) return { text: '今日截止', tone: 'danger' }
  if (days <= 3) return { text: `${days} 天内截止`, tone: 'danger' }
  if (days <= 7) return { text: `${days} 天内截止`, tone: 'warning' }
  return { text: parsed.text, tone: 'normal' }
}
