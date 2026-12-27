import type { Budget as B } from '../types'
import { money } from '../types'

/** Green below 75%, amber from 75%, red at 100%. The words say it too, so colour is never alone. */
export default function Budget({ budget: b, currency, onOpen }: { budget: B; currency: string; onOpen: () => void }) {
  const pct = (b.spent / b.limit_amount) * 100
  const left = b.limit_amount - b.spent
  return (
    <li className="budget">
      <button onClick={onOpen}>
        <span className="budget-top">
          <b>{b.category_icon} {b.category_name}</b>
          <span className={pct >= 100 ? 'down' : pct >= 75 ? 'warn' : ''}>{left < 0 ? `${money(-left, currency)} over` : `${money(left, currency)} left`}</span>
        </span>
        <span className="bar" role="img" aria-label={`${Math.round(pct)}% used`}>
          <i style={{ width: `${Math.min(pct, 100)}%`, background: pct >= 100 ? 'var(--expense)' : pct >= 75 ? 'var(--amber-bar)' : 'var(--income)' }} />
        </span>
        <span className="quiet">{money(b.spent, currency)} of {money(b.limit_amount, currency)}{b.period_months > 1 && ` over ${b.period_months} months`}</span>
      </button>
    </li>
  )
}
