import { useState, type FormEvent } from 'react'
import { monthOf, monthRange, todayISO } from '../lib/months'

interface Props { busy: boolean; error: string; onSave: (payday: number, income: number) => void; onSkip: () => void }

/** Two questions on a new account. With these, the calendar has something to say from the first day. */
export default function FirstSteps({ busy, error, onSave, onSkip }: Props) {
  const [payday, setPayday] = useState(1)
  const [income, setIncome] = useState('')
  const submit = (e: FormEvent) => { e.preventDefault(); onSave(payday, Number(income)) }
  return (
    <form className="sheet" style={{ marginBottom: 32 }} onSubmit={submit}>
      <h1>When is payday?</h1>
      <p className="quiet lede" style={{ margin: '8px 0 18px' }}>Fincura uses this to work out what you can spend each day. You can change it later in Settings.</p>
      <div className="form form--two" style={{ maxWidth: 560 }}>
        <label className="field">Salary comes on day
          <select className="input" value={payday} onChange={e => setPayday(Number(e.target.value))}>
            {Array.from({ length: 31 }, (_, i) => <option key={i} value={i + 1}>{i + 1}{i === 30 && ' (last day of the month)'}</option>)}
          </select>
          <small>Your month: {monthRange(monthOf(todayISO(), payday), payday)}</small>
        </label>
        <label className="field">Monthly take-home
          <input className="input" type="number" inputMode="decimal" min="1" required value={income} onChange={e => setIncome(e.target.value)} placeholder="60000" />
        </label>
      </div>
      <p className="error" role="alert">{error}</p>
      <div className="row" style={{ marginTop: 16 }}>
        <button className="btn btn--main" disabled={busy}>Set up my calendar</button>
        <button type="button" className="link" onClick={onSkip}>Skip for now</button>
      </div>
    </form>
  )
}
