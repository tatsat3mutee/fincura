import type { Transaction } from '../types'
import { formatCurrency } from '../types'

interface Props { entry: Transaction; currency: string; who?: string; colour?: string; onOpen?: () => void }

export default function EntryRow({ entry: t, currency, who, colour, onOpen }: Props) {
  const meta = [who, t.category_name !== t.note && t.category_name, !who && t.visibility === 'shared' && 'shared'].filter(Boolean)
  const body = (
    <>
      <span className="item-icon" aria-hidden="true">{t.category_icon}</span>
      <span className="item-text">
        <b style={colour ? { color: colour } : undefined}>{t.note || t.category_name}</b>
        <small>{meta.join(', ')}</small>
      </span>
      <span className={'item-amt' + (t.type === 'income' ? ' up' : '')}>
        {t.type === 'income' ? '+' : ''}{formatCurrency(t.amount, currency)}
      </span>
    </>
  )
  return <li>{onOpen ? <button className="item" onClick={onOpen}>{body}</button> : <div className="item">{body}</div>}</li>
}
