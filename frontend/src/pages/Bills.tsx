import { useState } from 'react'
import { api } from '../api/client'
import BillForm, { EVERY } from '../components/BillForm'
import BillRow from '../components/BillRow'
import MonthNav from '../components/MonthNav'
import { useAuth } from '../context/AuthContext'
import { payBill, undoBill } from '../lib/bills'
import { messageOf, useLoad } from '../lib/hooks'
import { dayShort, monthOf, shiftMonth, todayISO } from '../lib/months'
import { useAppStore } from '../store/useAppStore'
import type { Bill, BillDue } from '../types'
import { formatCurrency, money } from '../types'

interface Repeat { category_id: number; type: string; amount: number; note: string; pattern: string; last_date: string }

/** Bills are always the person's own, so this page ignores the Mine/Home switch. */
export default function Bills() {
  const { user } = useAuth()
  const { household, changed, addToast } = useAppStore()
  const currency = user!.currency
  const startDay = user!.month_start_day
  const today = todayISO()
  const thisMonth = monthOf(today, startDay)
  const [picked, setPicked] = useState<string | null>(null)
  const month = picked ?? thisMonth
  const { data: dues, error } = useLoad<BillDue[]>(`/bills/due?month=${month}&today=${today}`)
  const { data: bills } = useLoad<Bill[]>('/bills')
  const { data: found } = useLoad<Repeat[]>(`/recurring/detect?today=${today}`)
  const [form, setForm] = useState<Partial<Bill> | null>(null)

  const unpaid = dues?.filter(d => !d.paid).reduce((s, d) => s + d.amount, 0) ?? 0
  const repeats = found?.filter(r => r.type === 'expense' && r.pattern === 'monthly' && r.note).slice(0, 5) ?? []

  async function remove(b: Partial<Bill>) {
    if (!confirm(`Delete ${b.name}? Expenses you already paid stay in your entries.`)) return
    try {
      await api.del(`/bills/${b.id}`)
      setForm(null); changed()
      addToast('success', `${b.name} deleted`)
    } catch (e) { addToast('error', messageOf(e)) }
  }

  return (
    <div className="sheet">
      <div className="sheet-head">
        <h1>Bills</h1>
        <MonthNav month={month} thisMonth={thisMonth} startDay={startDay} ahead={12} onChange={setPicked} />
        <button className="btn btn--main" onClick={() => setForm({})}>Add bill</button>
      </div>
      {error && <p className="empty">{error}</p>}
      {dues && dues.length > 0 && (
        <>
          <p className="quiet">{unpaid > 0 ? `${money(unpaid, currency)} still to pay. Your daily amount already keeps this aside.` : 'All paid.'}</p>
          <ul className="list" style={{ marginTop: 12 }}>
            {dues.map(d => <BillRow key={d.bill_id + d.due_date} bill={d} currency={currency} onPay={() => payBill(d)} onUndo={() => undoBill(d)} />)}
          </ul>
        </>
      )}
      {dues?.length === 0 && (
        <p className="empty">{bills?.length ? 'No bills fall in this month.' : 'Add rent, EMIs, school fees and subscriptions. They appear on your calendar, and the money is kept aside until you pay.'}</p>
      )}

      {repeats.length > 0 && (
        <section className="block">
          <h2>Looks like a bill</h2>
          <p className="quiet">These repeat every month in your entries.</p>
          <ul className="list" style={{ marginTop: 10 }}>
            {repeats.map(r => (
              <li key={r.note + r.amount} className="bill" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
                <span className="item-text"><b style={{ textTransform: 'capitalize' }}>{r.note}</b><small>{formatCurrency(r.amount, currency)}, last on {dayShort(r.last_date)}</small></span>
                <button className="btn btn--line" aria-label={`Add ${r.note} as a bill`} onClick={() => setForm({
                  name: r.note.charAt(0).toUpperCase() + r.note.slice(1), amount: r.amount, category_id: r.category_id,
                  first_due: `${shiftMonth(r.last_date.slice(0, 7), 1)}-${r.last_date.slice(8) > '28' ? '28' : r.last_date.slice(8)}`,
                })}>Add</button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {!!bills?.length && (
        <section className="block">
          <h2>Everything that repeats</h2>
          <ul className="list">
            {bills.map(b => (
              <li key={b.id}>
                <button className="item" onClick={() => setForm(b)}>
                  <span className="item-icon" aria-hidden="true">{b.category_icon}</span>
                  <span className="item-text"><b>{b.name}</b><small>{EVERY[b.every_months]}{b.last_due && ` until ${dayShort(b.last_due)} ${b.last_due.slice(0, 4)}`}{b.visibility === 'shared' && ', shared'}</small></span>
                  <span className="item-amt">{formatCurrency(b.amount, currency)}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {form && (
        <BillForm bill={form} household={household} onClose={() => setForm(null)}
          onSave={async draft => {
            await (form.id ? api.put(`/bills/${form.id}`, draft) : api.post('/bills', draft))
            setForm(null); changed()
            addToast('success', form.id ? 'Changes saved' : `${draft.name} is on your calendar`)
          }}
          onDelete={form.id ? () => remove(form) : undefined} />
      )}
    </div>
  )
}
