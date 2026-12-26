import { monthYear, parseDay } from '../lib/months'
import type { Goal } from '../types'
import { money } from '../types'

interface Props { goal: Goal; currency: string; pace?: string; onDeposit: () => void; onEdit: () => void }

export default function GoalCard({ goal: g, currency, pace, onDeposit, onEdit }: Props) {
  const pct = Math.min((g.saved_amount / g.target_amount) * 100, 100)
  const left = g.target_amount - g.saved_amount
  const now = new Date()
  const due = g.target_date ? parseDay(g.target_date) : null
  const months = due ? (due.getFullYear() - now.getFullYear()) * 12 + due.getMonth() - now.getMonth() : 0
  const done = left <= 0

  return (
    <li className="budget">
      <div className="budget-top">
        <h2>{g.icon} {g.name}</h2>
        <button className="link" onClick={onEdit} aria-label={`Edit ${g.name}`}>Edit</button>
      </div>
      <span className="bar" role="img" aria-label={`${Math.round(pct)}% saved`} style={{ margin: '8px 0' }}><i style={{ width: `${pct}%` }} /></span>
      <p><b>{money(g.saved_amount, currency)}</b> of {money(g.target_amount, currency)}</p>
      <p className="quiet">
        {done ? 'Done. Well saved.'
          : due && due < now ? `The date has passed, with ${money(left, currency)} to go.`
          : due ? `Save ${money(left / Math.max(months, 1), currency)} a month to get there by ${monthYear(g.target_date!.slice(0, 7))}.`
          : pace ? `At your recent pace you get there around ${monthYear(pace)}.`
          : `${money(left, currency)} to go.`}
        {(g.scheme_type || g.institution) && <><br />Kept in {[g.scheme_type, g.institution].filter(Boolean).join(', ')}</>}
      </p>
      {!done && <button className="btn btn--line" style={{ marginTop: 10 }} onClick={onDeposit}>Put money in</button>}
    </li>
  )
}
