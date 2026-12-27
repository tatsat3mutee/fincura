import { addDays, monthDays, monthOf, parseDay } from './months'
import type { MonthSheet } from '../types'

/** Made-up spending for the front page. The sheet follows whichever payday the visitor picks. */
export function sampleMonth(today: string, startDay: number): MonthSheet {
  const month = monthOf(today, startDay)
  const all = monthDays(month, startDay)
  const income = 60000
  // A fixed pattern by date, so moving the slider moves the frame and not the spending
  const spentOn = (day: string) => {
    const d = parseDay(day)
    const seed = (d.getDate() * 7 + d.getMonth() * 13) % 11
    if (seed === 3) return 0
    return [120, 340, 80, 0, 560, 210, 1450, 95, 420, 780, 160][seed] + (d.getDay() === 0 ? 640 : 0)
  }
  const bills = ([['Rent', 5, 18000], ['EMI', 12, 6500], ['Wifi', 20, 799]] as const).flatMap(([name, on, amount], i) => {
    const due = all.find(d => Number(d.slice(8)) === on)
    return due ? [{
      bill_id: i, name, amount, due_date: due, category_name: '', category_icon: '',
      paid: due <= today, paid_on: due <= today ? due : null, overdue: false,
    }] : []
  })
  const days = all.filter(d => d <= today).map(date => {
    const spent = spentOn(date) + bills.filter(b => b.due_date === date).reduce((s, b) => s + b.amount, 0)
    return { date, spent, income: 0, by: {} }
  }).filter(d => d.spent)
  const spent = days.reduce((s, d) => s + d.spent, 0)
  const bills_due = bills.filter(b => !b.paid).reduce((s, b) => s + b.amount, 0)
  const days_left = all.filter(d => d >= today).length
  return {
    scope: 'mine', month, this_month: month, start_day: startDay, start: all[0], end: addDays(all[0], all.length - 1), today,
    days, income: 0, planned_income: income, spent, limit: income, left: income - spent, bills_due, days_left,
    per_day: (income - spent - bills_due) / days_left, bills, people: [], household_name: null,
  }
}
