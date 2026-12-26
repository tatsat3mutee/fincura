import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { personText } from '../components/Calendar'
import EntryRow from '../components/EntryRow'
import MonthNav from '../components/MonthNav'
import { useAuth } from '../context/AuthContext'
import { messageOf, useCategories, useLoad, useMonth } from '../lib/hooks'
import { dayLong } from '../lib/months'
import { useAppStore } from '../store/useAppStore'
import type { Transaction } from '../types'
import { money } from '../types'
import EntryEditor from './EntryEditor'

const PAGE = 100

export default function Entries() {
  const { user } = useAuth()
  const { scope, month, setMonth, thisMonth, startDay, currency } = useMonth()
  const { household, setAdding, addToast, version } = useAppStore()
  const { categories } = useCategories()
  const [type, setType] = useState('')
  const [category, setCategory] = useState('')
  const [typed, setTyped] = useState('')
  const [q, setQ] = useState('')
  const [open, setOpen] = useState<Transaction | null>(null)
  const [more, setMore] = useState<Transaction[]>([])

  useEffect(() => { const t = setTimeout(() => setQ(typed.trim()), 300); return () => clearTimeout(t) }, [typed])

  // Searching looks through everything; otherwise one month at a time
  const params = new URLSearchParams({ scope, limit: String(PAGE) })
  if (q) params.set('q', q); else params.set('month', month)
  if (type) params.set('type', type)
  if (category) params.set('category_id', category)
  const path = `/transactions?${params}`
  const { data, error } = useLoad<Transaction[]>(path)
  useEffect(() => setMore([]), [path, version])

  const rows = [...(data ?? []), ...more]
  const complete = rows.length % PAGE !== 0 || rows.length === 0
  const days = new Map<string, Transaction[]>()
  rows.forEach(t => days.set(t.txn_date, [...(days.get(t.txn_date) ?? []), t]))

  const save = (kind: 'csv' | 'pdf') =>
    api.download(kind === 'pdf' ? `/export/pdf/${month}` : `/export/csv?year=${month.slice(0, 4)}`,
      kind === 'pdf' ? `fincura-${month}.pdf` : `fincura-${month.slice(0, 4)}.csv`)
      .catch(e => addToast('error', messageOf(e)))

  return (
    <div className="sheet">
      <div className="sheet-head">
        <h1>Entries</h1>
        {!q && <MonthNav month={month} thisMonth={thisMonth} startDay={startDay} onChange={setMonth} />}
        <button className="btn btn--main" onClick={() => setAdding(true)}>Add entry</button>
      </div>
      <div className="form">
        <label className="field">Search all entries
          <input className="input" type="search" value={typed} onChange={e => setTyped(e.target.value)} placeholder="Swiggy" />
        </label>
        <div className="form form--two">
        <label className="field">Category
          <select className="input" value={category} onChange={e => setCategory(e.target.value)}>
            <option value="">All categories</option>
            {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </label>
        <label className="field">Type
          <select className="input" value={type} onChange={e => setType(e.target.value)}>
            <option value="">Money in and out</option>
            <option value="expense">Expenses</option>
            <option value="income">Income</option>
          </select>
        </label>
        </div>
      </div>

      {error && <p className="empty">{error}</p>}
      {data && rows.length === 0 && (
        <div className="empty">
          <p>{q || type || category ? 'Nothing matches. Try fewer filters.' : 'Nothing added this month yet.'}</p>
        </div>
      )}
      {[...days].map(([day, list]) => {
        const spent = list.reduce((s, t) => s + (t.type === 'expense' ? t.amount : 0), 0)
        return (
          <section key={day}>
            <h2 className="day-head" style={{ font: 'inherit', fontWeight: 600 }}>
              <span>{dayLong(day)}{q && `, ${day.slice(0, 4)}`}</span>{spent > 0 && <span className="quiet">{money(spent, currency)}</span>}
            </h2>
            <ul className="list">
              {list.map(t => {
                const i = scope === 'home' ? household?.members.findIndex(m => m.id === t.user_id) ?? -1 : -1
                return <EntryRow key={t.id} entry={t} currency={currency} who={scope === 'home' ? t.added_by : undefined}
                  colour={i >= 0 ? personText(i) : undefined} onOpen={t.user_id === user!.id ? () => setOpen(t) : undefined} />
              })}
            </ul>
          </section>
        )
      })}
      {!complete && (
        <button className="btn btn--line" style={{ marginTop: 20 }}
          onClick={() => api.get<Transaction[]>(`${path}&offset=${rows.length}`).then(d => setMore(m => [...m, ...d])).catch(e => addToast('error', messageOf(e)))}>
          Show older entries
        </button>
      )}
      {scope === 'mine' && (
        <div className="block row">
          <button className="btn btn--line" onClick={() => save('pdf')}>Save month as PDF</button>
          <button className="btn btn--line" onClick={() => save('csv')}>Save {month.slice(0, 4)} as CSV</button>
        </div>
      )}
      {open && <EntryEditor entry={open} onClose={() => setOpen(null)} />}
    </div>
  )
}
