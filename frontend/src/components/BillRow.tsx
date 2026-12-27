import { parseDay } from '../lib/months'
import type { BillDue } from '../types'
import { formatCurrency } from '../types'

interface Props { bill: BillDue; currency: string; onPay: () => void; onUndo: () => void }

export default function BillRow({ bill: b, currency, onPay, onUndo }: Props) {
  const d = parseDay(b.due_date)
  return (
    <li className="bill">
      <div className="bill-date"><b>{d.getDate()}</b><small>{d.toLocaleDateString('en-IN', { month: 'short' })}</small></div>
      <span className="item-text">
        <b>{b.name}</b>
        <small>{formatCurrency(b.amount, currency)}{b.paid ? ', paid' : b.overdue ? <>, <span className="down">overdue</span></> : ''}</small>
      </span>
      {b.paid
        ? <button className="link" onClick={onUndo} aria-label={`Undo payment of ${b.name}`}>Undo</button>
        : <button className="btn btn--main" onClick={onPay} aria-label={`Mark paid: ${b.name}`}>Mark paid</button>}
    </li>
  )
}
