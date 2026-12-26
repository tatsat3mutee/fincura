import MonthlyTrendChart from '../components/charts/MonthlyTrendChart'
import MonthNav from '../components/MonthNav'
import { useLoad, useMonth } from '../lib/hooks'
import type { CategoryBreakdown, MonthlyTrendData } from '../types'
import { money } from '../types'

interface Unusual { category: string; icon: string; avg_3m: number; current_month: number; ratio: number }
interface Projection { spent_so_far: number; day_of_month: number; projected_month_total: number }

export default function Reports() {
  const { scope, month, setMonth, thisMonth, startDay, today, currency } = useMonth()
  const mine = scope === 'mine'
  const { data: split, error } = useLoad<CategoryBreakdown>(`/charts/category-breakdown?month=${month}&scope=${scope}`)
  const { data: trend } = useLoad<MonthlyTrendData>(mine ? `/charts/monthly-trend?months=6&today=${today}` : null)
  const { data: unusual } = useLoad<Unusual[]>(mine ? `/insights/anomalies?today=${today}` : null)
  const { data: end } = useLoad<Projection>(mine ? `/insights/month-projection?today=${today}` : null)
  const rs = (n: number) => money(n, currency)
  const total = split?.amounts.reduce((a, b) => a + b, 0) ?? 0
  const top = Math.max(...(split?.amounts ?? []), 1)

  return (
    <div className="sheet">
      <div className="sheet-head">
        <h1>Where it went</h1>
        <MonthNav month={month} thisMonth={thisMonth} startDay={startDay} onChange={setMonth} />
      </div>
      {error && <p className="empty">{error}</p>}
      {split && total === 0 && <p className="empty">{mine ? 'Nothing spent this month yet.' : 'Nothing shared this month yet.'}</p>}
      {split && total > 0 && (
        <ul className="stack">
          {split.labels.map((name, i) => (
            <li key={name}>
              <div className="budget-top" style={{ marginBottom: 5 }}>
                <b>{split.icons[i]} {name}</b><span>{rs(split.amounts[i])} <span className="quiet">{Math.round(split.amounts[i] / total * 100)}%</span></span>
              </div>
              <span className="bar"><i style={{ width: `${split.amounts[i] / top * 100}%`, background: 'var(--spend-fill)' }} /></span>
            </li>
          ))}
        </ul>
      )}
      {mine && month === thisMonth && end && end.day_of_month >= 5 && end.spent_so_far > 0 && (
        <section className="block">
          <h2>If the month goes on like this</h2>
          <p className="lede">You would spend about <b>{rs(end.projected_month_total)}</b> in all. Rent and other one-off payments early in the month make this look higher than it will be.</p>
        </section>
      )}
      {mine && month === thisMonth && !!unusual?.length && (
        <section className="block">
          <h2>More than usual</h2>
          <ul className="list">
            {unusual.map(u => <li key={u.category} className="budget-top" style={{ padding: '12px 0' }}><b>{u.icon} {u.category}</b><span>{rs(u.current_month)}, usually {rs(u.avg_3m)}</span></li>)}
          </ul>
        </section>
      )}
      {trend && trend.income.concat(trend.expense).some(Boolean) && (
        <section className="block">
          <h2>Last six months</h2>
          <div className="chart"><MonthlyTrendChart data={trend} currency={currency} /></div>
        </section>
      )}
    </div>
  )
}
