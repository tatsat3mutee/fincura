import { useState, type FormEvent } from 'react'
import { api } from '../api/client'
import Dialog from '../components/Dialog'
import GoalCard from '../components/GoalCard'
import { useAuth } from '../context/AuthContext'
import { useLoad, useSave } from '../lib/hooks'
import { todayISO } from '../lib/months'
import { useAppStore } from '../store/useAppStore'
import type { Goal } from '../types'
import { money } from '../types'

const ICONS = ['🎯', '🏠', '✈️', '🛵', '🚗', '💍', '📚', '💻', '🎓', '🏥', '🪔', '👶']
const PLACES = ['Savings account', 'Fixed deposit', 'Recurring deposit', 'PPF', 'NPS', 'Sukanya Samriddhi', 'NSC', 'Mutual fund', 'Gold', 'Chit fund', 'Cash', 'Other']

export default function Goals() {
  const { user } = useAuth()
  const currency = user!.currency
  const { data: goals, error } = useLoad<Goal[]>('/goals')
  const { data: pace } = useLoad<{ id: number; estimated_completion: string | null }[]>(`/insights/goal-projections?today=${todayISO()}`)
  const [form, setForm] = useState<{ goal?: Goal } | null>(null)
  const [deposit, setDeposit] = useState<Goal | null>(null)

  return (
    <div className="sheet">
      <div className="sheet-head"><h1>Goals</h1><button className="btn btn--main" onClick={() => setForm({})}>Add goal</button></div>
      {error && <p className="empty">{error}</p>}
      {goals?.length === 0 && <p className="empty">What are you saving for? Add a trip, a scooter or an emergency fund, and see how much to put away each month.</p>}
      <ul className="budget-list">
        {goals?.map(g => (
          <GoalCard key={g.id} goal={g} currency={currency} pace={pace?.find(p => p.id === g.id)?.estimated_completion ?? undefined}
            onEdit={() => setForm({ goal: g })} onDeposit={() => setDeposit(g)} />
        ))}
      </ul>
      {form && <GoalForm goal={form.goal} onClose={() => setForm(null)} />}
      {deposit && <Deposit goal={deposit} currency={currency} onClose={() => setDeposit(null)} />}
    </div>
  )
}

function GoalForm({ goal: g, onClose }: { goal?: Goal; onClose: () => void }) {
  const { changed, addToast } = useAppStore()
  const [name, setName] = useState(g?.name ?? '')
  const [target, setTarget] = useState(g ? String(g.target_amount) : '')
  const [saved, setSaved] = useState('')
  const [date, setDate] = useState(g?.target_date ?? '')
  const [icon, setIcon] = useState(g?.icon ?? '🎯')
  const [place, setPlace] = useState(g?.scheme_type ?? '')
  const [bank, setBank] = useState(g?.institution ?? '')
  const { busy, error, setError, save } = useSave()

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return setError('Give the goal a name.')
    if (!(Number(target) > 0)) return setError('Enter how much you need.')
    const body = { name: name.trim(), target_amount: Number(target), target_date: date || null, icon, scheme_type: place || null, institution: bank.trim() || null }
    if (await save(() => g ? api.put(`/goals/${g.id}`, body) : api.post('/goals', { ...body, saved_amount: Number(saved) || 0 }))) {
      onClose(); changed(); addToast('success', g ? 'Changes saved' : 'Goal added')
    }
  }
  async function remove() {
    if (confirm(`Delete ${g!.name}? Money you already put in stays in your entries.`) && await save(() => api.del(`/goals/${g!.id}`))) {
      onClose(); changed(); addToast('success', 'Goal deleted')
    }
  }

  return (
    <Dialog title={g ? 'Edit goal' : 'Add a goal'} onClose={onClose}>
      <form className="form" onSubmit={submit} noValidate>
        <label className="field">Saving for<input className="input" data-first autoFocus={!g} value={name} maxLength={100} onChange={e => setName(e.target.value)} placeholder="Goa trip" /></label>
        <div className="chips" role="group" aria-label="Picture">
          {ICONS.map(i => <button key={i} type="button" className="chip" aria-pressed={i === icon} onClick={() => setIcon(i)}>{i}</button>)}
        </div>
        <div className="form form--two">
          <label className="field">Amount needed<input className="input" type="number" inputMode="decimal" min="0" value={target} onChange={e => setTarget(e.target.value)} placeholder="40000" /></label>
          {!g && <label className="field">Saved already<input className="input" type="number" inputMode="decimal" min="0" value={saved} onChange={e => setSaved(e.target.value)} placeholder="0" /></label>}
          <label className="field">By when<input className="input" type="date" value={date} onChange={e => setDate(e.target.value)} /></label>
          <label className="field">Where you keep it
            <select className="input" value={place} onChange={e => setPlace(e.target.value)}>
              <option value="">Not decided</option>
              {[...new Set([...PLACES, ...(place ? [place] : [])])].map(p => <option key={p}>{p}</option>)}
            </select>
          </label>
          <label className="field">Bank or app<input className="input" value={bank} maxLength={200} onChange={e => setBank(e.target.value)} placeholder="SBI" /></label>
        </div>
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>{g ? 'Save changes' : 'Add goal'}</button>
        {g && <button type="button" className="btn btn--danger btn--wide" onClick={remove}>Delete goal</button>}
      </form>
    </Dialog>
  )
}

function Deposit({ goal: g, currency, onClose }: { goal: Goal; currency: string; onClose: () => void }) {
  const { changed, addToast } = useAppStore()
  const [amount, setAmount] = useState('')
  const { busy, error, setError, save } = useSave()
  const left = g.target_amount - g.saved_amount

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!(Number(amount) > 0)) return setError('Enter an amount above 0.')
    if (Number(amount) > left) return setError(`Only ${money(left, currency)} is left for this goal.`)
    if (await save(() => api.post(`/goals/${g.id}/deposit`, { amount: Number(amount), on: todayISO() }))) {
      onClose(); changed(); addToast('success', `${money(Number(amount), currency)} put into ${g.name}`)
    }
  }
  return (
    <Dialog title={`Put money into ${g.name}`} onClose={onClose}>
      <form className="form" onSubmit={submit} noValidate>
        <label className="field">Amount <small>This also adds an expense under Savings, so your daily amount stays right.</small>
          <input className="input input--money" type="number" inputMode="decimal" min="0" step="0.01" autoFocus data-first value={amount} onChange={e => setAmount(e.target.value)} placeholder="0" />
        </label>
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>Put money in</button>
      </form>
    </Dialog>
  )
}
