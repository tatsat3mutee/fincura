import { addDays } from './months'

export interface QuickEntry { amount: number; note: string; day: string; type: 'expense' | 'income' }

const UNITS: Record<string, number> = { k: 1e3, l: 1e5, lakh: 1e5 }
const AMOUNT = /(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d{1,2})?)\s*(k|l|lakh)?\s*(?:₹|rs\.?|rupees|rupaye|\/-)?(?=\s|$)/gi
const DAYS: [RegExp, number][] = [
  [/\b(day before yesterday|parso|parson)\b/i, -2],
  [/\b(yesterday|kal)\b/i, -1],
  [/\b(today|aaj)\b/i, 0],
]

/**
 * Reads a line such as "auto 120", "₹1,250 bigbasket kal", "2 chai 40" or "+52000 salary".
 * The last number is the amount, so quantities can come first. Returns null until there is an amount.
 */
export function parseQuick(text: string, day: string, today: string): QuickEntry | null {
  let rest = ` ${text.trim()} `
  let when = day
  for (const [word, back] of DAYS) {
    if (word.test(rest)) {
      when = addDays(today, back)
      rest = rest.replace(word, ' ')
      break
    }
  }
  const plus = /^\s*\+/.test(rest)
  rest = rest.replace(/^\s*\+/, ' ')
  const all = [...rest.matchAll(AMOUNT)].filter(m => /[\s]|^$/.test(rest[(m.index ?? 0) - 1] ?? '') || /^\s|^₹|^rs|^inr/i.test(m[0]))
  const last = all[all.length - 1]
  if (!last) return null
  const amount = Math.round(Number(last[1].replace(/,/g, '')) * (UNITS[(last[2] ?? '').toLowerCase()] ?? 1) * 100) / 100
  if (!(amount > 0)) return null
  const at = last.index ?? 0
  const note = (rest.slice(0, at) + ' ' + rest.slice(at + last[0].length))
    .replace(/\s+/g, ' ').trim().replace(/^(for|on|spent|paid)\s+/i, '').replace(/\s+(for|on)$/i, '')
  const type = plus || /\b(salary|received|refund|cashback|stipend)\b/i.test(note) ? 'income' : 'expense'
  return { amount, note, day: when, type }
}
