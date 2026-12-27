import { monthRange, monthYear, shiftMonth } from '../lib/months'

interface Props { month: string; thisMonth: string; startDay: number; onChange: (month: string | null) => void; ahead?: number }

export default function MonthNav({ month, thisMonth, startDay, onChange, ahead = 0 }: Props) {
  const go = (by: number) => {
    const next = shiftMonth(month, by)
    onChange(next === thisMonth ? null : next)
  }
  return (
    <div className="month-nav">
      <button className="round" onClick={() => go(-1)} aria-label="Previous month">‹</button>
      <p aria-live="polite">{monthYear(month)}{startDay > 1 && <small>{monthRange(month, startDay)}</small>}</p>
      <button className="round" onClick={() => go(1)} disabled={month >= shiftMonth(thisMonth, ahead)} aria-label="Next month">›</button>
    </div>
  )
}
