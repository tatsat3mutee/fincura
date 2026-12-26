import { useState, type FormEvent, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { messageOf, useSave } from '../lib/hooks'
import { monthOf, monthRange, monthYear, todayISO } from '../lib/months'
import { applyTheme, getTheme, type Theme } from '../lib/theme'
import { useAppStore } from '../store/useAppStore'
import type { User } from '../types'

function Section({ title, children }: { title: string; children: ReactNode }) {
  return <section className="block"><h2>{title}</h2>{children}</section>
}

export default function Settings() {
  const { user, setUser, logout } = useAuth()
  const { addToast, changed, setMonth, household } = useAppStore()
  const u = user!
  const [name, setName] = useState(u.name)
  const [currency, setCurrency] = useState(u.currency)
  const [payday, setPayday] = useState(u.month_start_day)
  const [upi, setUpi] = useState(u.upi_id ?? '')
  const [theme, setTheme] = useState<Theme>(getTheme)
  const [oldPwd, setOldPwd] = useState('')
  const [newPwd, setNewPwd] = useState('')
  const [sure, setSure] = useState('')
  const about = useSave(), pay = useSave(), upiSave = useSave(), pwd = useSave(), del = useSave()
  const month = monthOf(todayISO(), payday)

  const update = (s: ReturnType<typeof useSave>, body: object, done: string) => async (e: FormEvent) => {
    e.preventDefault()
    if (await s.save(async () => setUser(await api.put<User>('/profile', body)))) { setMonth(null); changed(); addToast('success', done) }
  }
  const file = (path: string, as: string) => api.download(path, as).catch(e => addToast('error', messageOf(e)))

  return (
    <div className="sheet">
      <h1>Settings</h1>

      <Section title="Payday">
        <form className="form" style={{ maxWidth: 480 }} onSubmit={update(pay, { month_start_day: payday }, 'Payday saved')}>
          <label className="field">The day your salary lands
            <small>Your month, budgets and reports all start on this day.</small>
            <select className="input" value={payday} onChange={e => setPayday(Number(e.target.value))}>
              {Array.from({ length: 31 }, (_, i) => <option key={i} value={i + 1}>{i + 1}{i === 0 && ' (calendar month)'}{i === 30 && ' (last day of the month)'}</option>)}
            </select>
          </label>
          <p className="quiet">{monthYear(month)} will run from {monthRange(month, payday)}.{payday > 28 && ' Shorter months start on their last day.'}</p>
          <p className="error" role="alert">{pay.error}</p>
          <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={pay.busy || payday === u.month_start_day}>Save payday</button>
        </form>
      </Section>

      <Section title="UPI ID">
        <form className="form" style={{ maxWidth: 480 }} onSubmit={update(upiSave, { upi_id: upi }, upi ? 'UPI ID saved' : 'UPI ID removed')}>
          <label className="field">For people who owe you
            <small>Splits use it to make a QR code. Fincura never touches the payment.</small>
            <input className="input" value={upi} onChange={e => setUpi(e.target.value)} placeholder="name@okaxis" autoCapitalize="none" autoCorrect="off" spellCheck={false} />
          </label>
          <p className="error" role="alert">{upiSave.error}</p>
          <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={upiSave.busy || upi === (u.upi_id ?? '')}>Save UPI ID</button>
        </form>
      </Section>

      <Section title="You">
        <form className="form" style={{ maxWidth: 480 }} onSubmit={update(about, { name, currency }, 'Details saved')}>
          <label className="field">Name<input className="input" value={name} maxLength={100} required onChange={e => setName(e.target.value)} /></label>
          <label className="field">Currency {household && <small>Leave your household to change it. Everyone in a household uses one currency.</small>}
            <select className="input" value={currency} disabled={!!household} onChange={e => setCurrency(e.target.value)}>
              {['INR', 'USD', 'EUR', 'GBP', 'JPY'].map(c => <option key={c}>{c}</option>)}
            </select>
          </label>
          <p className="quiet">{u.email}, {u.email_verified ? 'verified' : 'not verified yet'}</p>
          <p className="error" role="alert">{about.error}</p>
          <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={about.busy}>Save details</button>
        </form>
      </Section>

      <Section title="Look">
        <div className="seg" role="group" aria-label="Theme">
          {([['system', 'Same as phone'], ['light', 'Light'], ['dark', 'Dark']] as const).map(([k, v]) => (
            <button key={k} aria-pressed={theme === k} onClick={() => { setTheme(k); applyTheme(k) }}>{v}</button>
          ))}
        </div>
      </Section>

      {u.has_password && (
        <Section title="Password">
          <form className="form" style={{ maxWidth: 480 }} onSubmit={async e => {
            e.preventDefault()
            if (await pwd.save(() => api.put('/profile/password', { old_password: oldPwd, new_password: newPwd }))) {
              setOldPwd(''); setNewPwd(''); addToast('success', 'Password changed. Other devices are signed out.')
            }
          }}>
            <input type="email" autoComplete="username" value={u.email} readOnly hidden />
            <label className="field">Current password<input className="input" type="password" autoComplete="current-password" required value={oldPwd} onChange={e => setOldPwd(e.target.value)} /></label>
            <label className="field">New password <small>At least 8 characters</small><input className="input" type="password" autoComplete="new-password" minLength={8} required value={newPwd} onChange={e => setNewPwd(e.target.value)} /></label>
            <p className="error" role="alert">{pwd.error}</p>
            <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={pwd.busy}>Change password</button>
          </form>
        </Section>
      )}

      <Section title="Your data">
        <p className="quiet lede">Take a copy whenever you like. What we keep and why is in the <Link to="/privacy">privacy notice</Link>.</p>
        <div className="row" style={{ marginTop: 14 }}>
          <button className="btn btn--line" onClick={() => file('/export/json', 'fincura-everything.json')}>Save everything</button>
          <button className="btn btn--line" onClick={() => file(`/export/csv?year=${month.slice(0, 4)}`, `fincura-${month.slice(0, 4)}.csv`)}>Save {month.slice(0, 4)} for Excel</button>
        </div>
      </Section>

      <Section title="Delete account">
        <p className="quiet lede">This removes your entries, bills, goals and splits for good. If you own a household, the next member takes it over.</p>
        <form className="form" style={{ maxWidth: 480, marginTop: 12 }} onSubmit={async e => {
          e.preventDefault()
          if (await del.save(() => api.del('/profile'))) { await logout(); window.location.href = '/' }
        }}>
          <label className="field">Type DELETE to confirm<input className="input" value={sure} onChange={e => setSure(e.target.value)} autoComplete="off" /></label>
          <p className="error" role="alert">{del.error}</p>
          <button className="btn btn--danger" style={{ justifySelf: 'start' }} disabled={del.busy || sure.trim().toUpperCase() !== 'DELETE'}>Delete my account</button>
        </form>
      </Section>
    </div>
  )
}
