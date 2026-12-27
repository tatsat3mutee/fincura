import { useEffect, useRef } from 'react'
import { addDays, dayLong, dayShort, monthName, parseDay } from '../lib/months'
import type { MonthSheet } from '../types'
import { money } from '../types'

interface Props {
  sheet: MonthSheet
  currency: string
  owner: string
  selected: string
  onSelect: (day: string) => void
  onMonth: (by: number) => void
}

const WEEK = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
export const personColour = (i: number) => `var(--p${i % 6})`
/** The darker or lighter version that stays readable as text. */
export const personText = (i: number) => `var(--t${i % 6})`

/** Short enough for a phone cell: 1.2k, 18k, 1.4L */
export function brief(n: number): string {
  const v = Math.round(n)
  if (v < 1000) return String(v)
  if (v < 100_000) return `${(v / 1000).toFixed(v < 9950 ? 1 : 0).replace(/\.0$/, '')}k`
  return `${(v / 100_000).toFixed(1).replace(/\.0$/, '')}L`
}

export default function Calendar({ sheet, currency, owner, selected, onSelect, onMonth }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const { start, end, today, start_day, per_day, scope } = sheet
  const live = sheet.month === sheet.this_month
  const home = scope === 'home'
  const byDay = new Map(sheet.days.map(d => [d.date, d]))
  const max = Math.max(...sheet.days.map(d => d.spent), 1)

  const days: string[] = []
  for (let d = start; d <= end; d = addDays(d, 1)) days.push(d)

  // Turn the page when the month or the person changes, not on every refresh
  const page = scope + sheet.month
  const last = useRef(page)
  useEffect(() => {
    if (last.current === page) return
    last.current = page
    const el = box.current!
    el.classList.remove('cal-turn')
    void el.offsetWidth
    el.classList.add('cal-turn')
  }, [page])

  function move(e: React.KeyboardEvent) {
    const by = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key]
    if (!by || !(e.target as HTMLElement).dataset.day) return
    e.preventDefault()
    const to = addDays(selected, by)
    if (to < start || to > end) return
    onSelect(to)
    box.current?.querySelector<HTMLElement>(`[data-day="${to}"]`)?.focus()
  }

  return (
    <section aria-label="Calendar">
      <div className="cal-tray">
      <div className="cal-sheet" ref={box}>
        <div className="cal-top">
          <h1>{monthName(sheet.month)}</h1>
          <p>{dayShort(start)} to {dayShort(end)}<small>{owner}, {sheet.month.slice(0, 4)}</small></p>
          <button className="round" onClick={() => onMonth(-1)} aria-label="Previous month">‹</button>
          <button className="round" onClick={() => onMonth(1)} disabled={live} aria-label="Next month">›</button>
        </div>
        <div className="cal-grid" onKeyDown={move}>
          {WEEK.map(w => <div key={w} className="cal-wd">{w}</div>)}
          {Array.from({ length: parseDay(start).getDay() }, (_, i) => <div key={'a' + i} className="cal-off" />)}
          {days.map(day => {
            const d = byDay.get(day)
            const n = Number(day.slice(8))
            const future = day > today
            const payday = day === start && start_day > 1
            const bills = sheet.bills.filter(b => b.due_date === day)
            const height = d?.spent ? Math.max(6, Math.sqrt(d.spent / max) * 34) : 0
            const forecast = future && live && per_day !== null && per_day > 0
            const label = [
              dayLong(day), payday && 'month starts', day === today && 'today',
              future ? (forecast ? `about ${money(per_day!, currency)} to spend` : 'to come') : `${money(d?.spent ?? 0, currency)} spent`,
              d?.income ? `${money(d.income, currency)} received` : '',
              ...bills.map(b => `${b.name} ${money(b.amount, currency)} ${b.paid ? 'paid' : b.overdue ? 'overdue' : 'due'}`),
            ].filter(Boolean).join(', ')
            return (
              <button key={day} data-day={day} aria-label={label} aria-current={day === selected ? 'date' : undefined}
                tabIndex={day === selected ? 0 : -1} onClick={() => onSelect(day)}
                className={['cal-day', day === today && 'cal-today', payday && 'cal-pay', future && 'cal-fut', day === selected && 'cal-sel'].filter(Boolean).join(' ')}>
                <span className="cal-n">{n}{n === 1 && !payday && start_day > 1 && <small>{dayShort(day).split(' ')[1]}</small>}</span>
                <span className="cal-a">
                  {forecast ? brief(per_day!) : d?.spent ? brief(d.spent) : d?.income ? <span className="cal-in">+{brief(d.income)}</span> : payday ? (home ? 'Starts' : 'Payday') : ''}
                </span>
                {bills.map(b => (
                  <span key={b.bill_id} className={'cal-bill' + (b.paid ? ' cal-bill--paid' : b.overdue ? ' cal-bill--late' : '')}>{b.name}</span>
                ))}
                {height > 0 && (
                  <span className="cal-fill" style={{ height: `${height}%` }}>
                    {home
                      ? sheet.people.map((p, i) => d!.by[p.id] ? <i key={p.id} style={{ flex: d!.by[p.id], background: personColour(i) }} /> : null)
                      : <i style={{ flex: 1, background: 'var(--spend-fill)' }} />}
                  </span>
                )}
              </button>
            )
          })}
          {Array.from({ length: 6 - parseDay(end).getDay() }, (_, i) => <div key={'z' + i} className="cal-off" />)}
        </div>
      </div>
      </div>
    </section>
  )
}
