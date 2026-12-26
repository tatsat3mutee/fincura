import { Link } from 'react-router-dom'
import { dayShort } from '../lib/months'
import type { MonthSheet } from '../types'
import { money } from '../types'
import { personColour } from './Calendar'

/** The one number people open the app for, and what it is made of. */
export default function MonthSummary({ sheet: s, currency }: { sheet: MonthSheet; currency: string }) {
  const rs = (n: number) => money(n, currency)
  const live = s.month === s.this_month

  if (s.scope === 'home') {
    return (
      <div className="cal-sum">
        <h2 className="cal-big">{rs(s.spent)}</h2>
        <p className="cal-lead">
          shared spending
          {s.left !== null && (s.left < 0 ? `, ${rs(-s.left)} over the shared budgets` : s.per_day !== null && s.per_day > 0 ? `, about ${rs(s.per_day)} a day left` : '')}
        </p>
        <div className="cal-who">
          {s.people.map((p, i) => (
            <section key={p.id}>
              <div><span>{p.name} paid</span><span>{rs(p.spent)}</span></div>
              <i><i style={{ height: '100%', width: `${s.spent ? (p.spent / s.spent) * 100 : 0}%`, background: personColour(i) }} /></i>
            </section>
          ))}
        </div>
      </div>
    )
  }

  if (s.left === null) {
    return (
      <div className="cal-sum">
        <h2 className="cal-big">{rs(s.spent)}</h2>
        <p className="cal-lead">spent this month. <Link to="/plan">Add your income</Link> to see what is left for each day.</p>
      </div>
    )
  }

  const short = s.per_day !== null && s.per_day <= 0
  return (
    <div className="cal-sum">
      <h2 className="cal-big">{rs(Math.abs(s.left))}</h2>
      <p className="cal-lead">
        {s.left < 0 ? 'over this month'
          : !live ? 'left at the end'
          : short ? `left, but ${rs(s.bills_due)} of bills are still due`
          : s.days_left === 1 ? 'left, and a new month starts tomorrow'
          : `left, about ${rs(s.per_day ?? 0)} a day until ${dayShort(s.end)}`}
      </p>
      <div className="cal-io">
        <div><span>{s.planned_income !== null ? 'Planned income' : 'Income'}</span><b>{rs(s.limit ?? 0)}</b></div>
        <div><span>Spent</span><b>{rs(s.spent)}</b></div>
        {s.bills_due > 0 && <div><span>Bills to pay</span><b>{rs(s.bills_due)}</b></div>}
      </div>
    </div>
  )
}
