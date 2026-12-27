import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import BillRow from '../components/BillRow'
import Calendar, { personText } from '../components/Calendar'
import EntryRow from '../components/EntryRow'
import FirstSteps from '../components/FirstSteps'
import MonthSummary from '../components/MonthSummary'
import QuickAdd from '../components/QuickAdd'
import { useAuth } from '../context/AuthContext'
import { payBill, undoBill } from '../lib/bills'
import { messageOf, useCategories, useLoad, useMonth, useSave } from '../lib/hooks'
import { dayLong, monthOf, shiftMonth } from '../lib/months'
import type { QuickEntry } from '../lib/quickAdd'
import EntryEditor from './EntryEditor'
import { useAppStore } from '../store/useAppStore'
import type { MonthSheet, Transaction, User } from '../types'
import '../styles/calendar.css'

export default function Home() {
  const { user, setUser } = useAuth()
  const { scope, month, setMonth, thisMonth, today, currency } = useMonth()
  const { addToast, changed } = useAppStore()
  const { categories } = useCategories()
  const { data: sheet, error, reload } = useLoad<MonthSheet>(`/charts/calendar?scope=${scope}&month=${month}&today=${today}`)
  const [picked, setPicked] = useState(today)
  const seenKey = `fincura_started_${user!.id}`
  const [seen, setSeen] = useState(() => localStorage.getItem(seenKey) === '1')
  const first = useSave()
  const [form, setForm] = useState<{ entry?: Transaction } | null>(null)

  const inMonth = (d: string) => !!sheet && d >= sheet.start && d <= sheet.end
  const day = inMonth(picked) ? picked : inMonth(today) ? today : sheet?.start ?? today
  const { data: entries } = useLoad<Transaction[]>(sheet ? `/transactions?scope=${scope}&day=${day}&limit=200` : null)
  useEffect(() => setPicked(today), [month, scope, today])

  const suggest = useCallback(
    (note: string, type: string) =>
      api.get<{ category_id: number }>(`/categories/suggest?type=${type}&note=${encodeURIComponent(note.slice(0, 200))}`)
        .then(r => r.category_id).catch(() => null),
    [],
  )

  async function add(e: QuickEntry, category: number): Promise<boolean> {
    try {
      const made = await api.post<Transaction>('/transactions', {
        type: e.type, amount: e.amount, category_id: category, note: e.note || null, txn_date: e.day,
        visibility: scope === 'home' ? 'shared' : 'personal',
      })
      setPicked(e.day)
      changed()
      addToast('success', `${made.note || made.category_name} added`, () => api.del(`/transactions/${made.id}`).then(changed).catch(x => addToast('error', messageOf(x))))
      return true
    } catch (err) {
      addToast('error', messageOf(err))
      return false
    }
  }

  if (!sheet) {
    return error
      ? <div className="sheet"><h1>Calendar</h1><p className="empty">{error}</p><button className="btn btn--main" onClick={reload}>Try again</button></div>
      : <p className="app-loading">Opening your calendar</p>
  }

  const fresh = !seen && scope === 'mine' && user!.month_start_day === 1 && sheet.planned_income === null && !sheet.income && !sheet.spent
  const bills = sheet.bills.filter(b => b.due_date === day)
  const future = day > today
  const step = (by: number) => { const next = shiftMonth(month, by); setMonth(next === thisMonth ? null : next) }

  return (
    <>
    {fresh && (
      <FirstSteps error={first.error} busy={first.busy} onSkip={() => { localStorage.setItem(seenKey, '1'); setSeen(true) }}
        onSave={(payday, income) => first.save(async () => {
          setUser(await api.put<User>('/profile', { month_start_day: payday }))
          await api.put('/profile/planned-income', { month: monthOf(today, payday), amount: income })
          localStorage.setItem(seenKey, '1')
          setMonth(null); changed()
        })} />
    )}
    <div className="cal">
      <div className="cal-main">
        <Calendar sheet={sheet} currency={currency} selected={day} onSelect={setPicked} onMonth={step}
          owner={scope === 'home' ? sheet.household_name ?? 'Home' : user!.name} />
      </div>
      <div className="cal-side">
        <MonthSummary sheet={sheet} currency={currency} />
        <section className="slip" aria-label="Selected day">
          <h2>{dayLong(day)}</h2>
          <ul className="list">
            {bills.map(b => <BillRow key={b.bill_id} bill={b} currency={currency} onPay={() => payBill(b)} onUndo={() => undoBill(b)} />)}
            {entries?.map(t => {
              const i = sheet.people.findIndex(p => p.id === t.user_id)
              return (
                <EntryRow key={t.id} entry={t} currency={currency} who={scope === 'home' ? t.added_by : undefined}
                  colour={i >= 0 ? personText(i) : undefined} onOpen={t.user_id === user!.id ? () => setForm({ entry: t }) : undefined} />
              )
            })}
            {entries?.length === 0 && bills.length === 0 && (
              <li className="quiet" style={{ padding: '14px 0' }}>{future ? 'This day is still to come.' : scope === 'home' ? 'Nothing shared this day.' : 'Nothing added this day.'}</li>
            )}
          </ul>
          {future
            ? <p className="quiet" style={{ marginTop: 12 }}>Something due that day? <Link to="/bills">Add it as a bill</Link>.</p>
            : <QuickAdd day={day} today={today} currency={currency} categories={categories} suggest={suggest} onAdd={add}
                sharedWith={scope === 'home' ? sheet.household_name ?? undefined : undefined} onForm={() => setForm({})} />}
        </section>
      </div>
      {form && <EntryEditor entry={form.entry} day={day} onClose={() => setForm(null)} />}
    </div>
    </>
  )
}
