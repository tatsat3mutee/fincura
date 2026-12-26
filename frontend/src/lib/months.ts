// Mirrors backend/services/months.py. A "salary month" is named after the month it starts in
// and runs from the start day to the day before the next start. Short months start on their last day.

const pad = (n: number) => String(n).padStart(2, '0')

export const iso = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

/** Local midnight for YYYY-MM-DD. new Date('2026-12-26') would mean UTC. */
export function parseDay(day: string): Date {
  const [y, m, d] = day.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export const todayISO = () => iso(new Date())

export function addDays(day: string, n: number): string {
  const d = parseDay(day)
  return iso(new Date(d.getFullYear(), d.getMonth(), d.getDate() + n))
}

export function shiftMonth(month: string, by: number): string {
  const [y, m] = month.split('-').map(Number)
  const d = new Date(y, m - 1 + by, 1)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`
}

export function firstDay(month: string, startDay: number): string {
  const [y, m] = month.split('-').map(Number)
  return `${month}-${pad(Math.min(startDay, new Date(y, m, 0).getDate()))}`
}

export function monthOf(day: string, startDay: number): string {
  const month = day.slice(0, 7)
  return day < firstDay(month, startDay) ? shiftMonth(month, -1) : month
}

export function monthDays(month: string, startDay: number): string[] {
  const end = firstDay(shiftMonth(month, 1), startDay)
  const days: string[] = []
  for (let d = firstDay(month, startDay); d < end; d = addDays(d, 1)) days.push(d)
  return days
}

const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat('en-IN', o)
const SHORT = fmt({ day: 'numeric', month: 'short' })
const LONG = fmt({ weekday: 'long', day: 'numeric', month: 'long' })
const MONTH = fmt({ month: 'long' })
const MONTH_YEAR = fmt({ month: 'long', year: 'numeric' })

export const dayShort = (day: string) => SHORT.format(parseDay(day))
export const dayLong = (day: string) => LONG.format(parseDay(day))
export const monthName = (month: string) => MONTH.format(parseDay(month + '-01'))
export const monthYear = (month: string) => MONTH_YEAR.format(parseDay(month + '-01'))

/** "December 2026", or "10 Dec to 9 Jan" when the month does not start on the 1st. */
export function monthRange(month: string, startDay: number): string {
  const days = monthDays(month, startDay)
  return `${dayShort(days[0])} to ${dayShort(days[days.length - 1])}`
}
