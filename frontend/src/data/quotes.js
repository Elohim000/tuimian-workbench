export const sidebarQuotes = [
  { text: '行远必自迩，登高必自卑。', source: '《礼记·中庸》' },
  { text: '道虽迩，不行不至；事虽小，不为不成。', source: '《荀子·修身》' },
  { text: '慎终如始，则无败事。', source: '《道德经》' },
  { text: '君子藏器于身，待时而动。', source: '《周易·系辞下》' },
  { text: '功崇惟志，业广惟勤。', source: '《尚书·周官》' },
  { text: '我们比任何时候都更接近梦想。' },
  { text: '努力本身就是最大的意义。' },
  { text: '你已经开始了，既然没有走到终点，就继续向前。' },
  { text: '你的价值，并不只由某一场考试决定。' },
  { text: '身在低谷，也可能正蕴藏着新的机会。' },
]

const SESSION_KEY = 'tuimian-sidebar-quote-index'

export function selectSidebarQuote(storage = globalThis.sessionStorage, random = Math.random) {
  let index
  try {
    const saved = Number.parseInt(storage?.getItem(SESSION_KEY), 10)
    if (Number.isInteger(saved) && saved >= 0 && saved < sidebarQuotes.length) index = saved
  } catch { /* 存储不可用时直接随机选择 */ }

  if (index === undefined) {
    index = Math.min(sidebarQuotes.length - 1, Math.floor(random() * sidebarQuotes.length))
    try { storage?.setItem(SESSION_KEY, String(index)) } catch { /* 不影响短句展示 */ }
  }
  return sidebarQuotes[index]
}
