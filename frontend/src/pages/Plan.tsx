import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLoad, useSave } from '../lib/hooks'
import { dayShort, monthName, monthOf, todayISO } from '../lib/months'
import { useAppStore } from '../store/useAppStore'
import type { MonthSheet } from '../types'
import { money } from '../types'

const RULES: Record<string, [string, number][]> = {
  '50/30/20': [['Needs, such as rent, food and bills', 50], ['Wants, such as eating out and shopping', 30], ['Savings and paying off debt', 20]],
  '60/20/20': [['Needs, for costly cities', 60], ['Wants', 20], ['Savings and paying off debt', 20]],
  '40/30/30': [['Needs', 40], ['Wants', 30], ['Savings, if you want to save faster', 30]],
}

/** Always the person's own plan, whichever way the Mine/Home switch is set. */
export default function Plan() {
  const { user } = useAuth()
  const { changed, addToast } = useAppStore()
  const today = todayISO()
  const month = monthOf(today, user!.month_start_day)
  const { data: s, error: loadError } = useLoad<MonthSheet>(`/charts/calendar?month=${month}&today=${today}`)
  const [amount, setAmount] = useState<string | null>(null)
  const [rule, setRule] = useState('50/30/20')
  const { busy, error, save } = useSave()
  const rs = (n: number) => money(n, user!.currency)

  useEffect(() => { if (s && amount === null) setAmount(s.planned_income ? String(s.planned_income) : '') }, [s, amount])

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (await save(() => api.put('/profile/planned-income', { month, amount: Number(amount) || 0 }))) {
      changed(); addToast('success', Number(amount) ? 'Income saved' : 'Planned income cleared')
    }
  }

  if (!s) return <div className="sheet"><h1>Plan</h1><p className="empty">{loadError}</p></div>
  const base = s.limit ?? 0

  return (
    <div className="sheet">
      <div className="sheet-head"><h1>Plan for {monthName(month)}</h1></div>
      <form className="form" style={{ maxWidth: 440 }} onSubmit={submit}>
        <label className="field">What comes in each month?
          <small>Take-home pay plus anything regular. It carries on to later months until you change it.</small>
          <input className="input input--money" type="number" inputMode="decimal" min="0" placeholder="60000" value={amount ?? ''} onChange={e => setAmount(e.target.value)} />
        </label>
        <p className="error" role="alert">{error}</p>
        <div className="row">
          <button className="btn btn--main" disabled={busy}>Save income</button>
          <span className="quiet">Your month starts on day {user!.month_start_day}. <Link to="/settings">Change payday</Link></span>
        </div>
      </form>

      {base > 0 && (
        <>
          <section className="block">
            <h2>Where it stands</h2>
            <div className="figures">
              <div><span>{s.planned_income !== null ? 'Planned income' : 'Income so far'}</span><b>{rs(base)}</b></div>
              <div><span>Spent</span><b>{rs(s.spent)}</b></div>
              <div><span>Bills to pay</span><b>{rs(s.bills_due)}</b></div>
              <div><span>Free to spend until {dayShort(s.end)}</span><b className={(s.left ?? 0) - s.bills_due < 0 ? 'down' : 'up'}>{rs((s.left ?? 0) - s.bills_due)}</b></div>
            </div>
          </section>
          <section className="block">
            <h2>Split your income</h2>
            <p className="quiet lede">A rule of thumb to start from. Turn the parts that suit you into <Link to="/budgets">budgets</Link>.</p>
            <div className="chips" style={{ margin: '14px 0' }}>
              {Object.keys(RULES).map(r => <button key={r} className="chip" aria-pressed={r === rule} onClick={() => setRule(r)}>{r}</button>)}
            </div>
            <ul className="list">
              {RULES[rule].map(([label, pct]) => <li key={label} className="budget-top" style={{ padding: '12px 0' }}><span>{label}</span><b>{rs(base * pct / 100)}</b></li>)}
            </ul>
          </section>
        </>
      )}
    </div>
  )
}
