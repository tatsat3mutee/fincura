import { useState, type FormEvent } from 'react'
import { api } from '../api/client'
import Budget from '../components/Budget'
import CategoryPicker from '../components/CategoryPicker'
import Dialog from '../components/Dialog'
import MonthNav from '../components/MonthNav'
import { messageOf, useLoad, useMonth, useSave } from '../lib/hooks'
import { useAppStore } from '../store/useAppStore'
import type { Budget as B } from '../types'
import { money } from '../types'

const PERIODS: Record<number, string> = { 1: 'One month', 2: '2 months', 3: '3 months', 6: '6 months', 12: 'One year' }

export default function Budgets() {
  const { scope, month, setMonth, thisMonth, startDay, currency } = useMonth()
  const { changed, addToast, household } = useAppStore()
  const { data, error } = useLoad<B[]>(`/budgets?month=${month}&scope=${scope}`)
  const [form, setForm] = useState<{ budget?: B } | null>(null)
  const limit = data?.reduce((s, b) => s + b.limit_amount, 0) ?? 0
  const spent = data?.reduce((s, b) => s + b.spent, 0) ?? 0

  async function copy() {
    try {
      const { copied } = await api.post<{ copied: number }>('/budgets/copy', { month, scope })
      changed()
      addToast('success', copied ? `${copied} budgets copied from last month` : 'Last month had no budgets to copy')
    } catch (e) { addToast('error', messageOf(e)) }
  }

  return (
    <div className="sheet">
      <div className="sheet-head">
        <h1>{scope === 'home' ? 'Shared budgets' : 'Budgets'}</h1>
        <MonthNav month={month} thisMonth={thisMonth} startDay={startDay} ahead={1} onChange={setMonth} />
        <button className="btn btn--main" onClick={() => setForm({})}>Add budget</button>
      </div>
      {error && <p className="empty">{error}</p>}
      {data?.length === 0 && (
        <div className="empty">
          <p>{scope === 'home' ? `Set a limit that everyone in ${household?.name ?? 'your household'} can see and spend from. Only shared entries count.` : 'Set a limit for the categories that run away from you, such as eating out or shopping.'}</p>
          <button className="btn btn--line" onClick={copy}>Copy last month’s budgets</button>
        </div>
      )}
      {!!data?.length && (
        <>
          <p className="quiet" style={{ marginBottom: 20 }}>{money(spent, currency)} spent of {money(limit, currency)} budgeted.</p>
          <ul className="budget-list">{data.map(b => <Budget key={b.id} budget={b} currency={currency} onOpen={() => setForm({ budget: b })} />)}</ul>
        </>
      )}
      {form && <Form budget={form.budget} onClose={() => setForm(null)} />}
    </div>
  )

}

function Form({ budget, onClose }: { budget?: B; onClose: () => void }) {
  const { scope, month } = useMonth()
  const { changed, addToast } = useAppStore()
  const [category, setCategory] = useState<number | null>(null)
  const [amount, setAmount] = useState(budget ? String(budget.limit_amount) : '')
  const [period, setPeriod] = useState(1)
  const { busy, error, setError, save } = useSave()

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!budget && !category) return setError('Pick a category.')
    if (!(Number(amount) > 0)) return setError('Enter an amount above 0.')
    const ok = await save(() => budget
      ? api.put(`/budgets/${budget.id}`, { amount: Number(amount), scope })
      : api.post('/budgets', { category_id: category, month, amount: Number(amount), period_months: period, scope }))
    if (ok) { onClose(); changed(); addToast('success', budget ? 'Changes saved' : 'Budget added') }
  }

  async function remove() {
    if (await save(() => api.del(`/budgets/${budget!.id}?scope=${scope}`))) { onClose(); changed(); addToast('success', 'Budget deleted') }
  }

  return (
    <Dialog title={budget ? budget.category_name : 'Add a budget'} onClose={onClose}>
      <form className="form" onSubmit={submit} noValidate>
        {!budget && <CategoryPicker kind="expense" value={category} onChange={setCategory} />}
        <label className="field">Limit
          <input className="input input--money" type="number" inputMode="decimal" min="0" value={amount} placeholder="5000" autoFocus={!!budget} data-first onChange={e => setAmount(e.target.value)} />
        </label>
        {!budget && (
          <label className="field">Lasts for
            <select className="input" value={period} onChange={e => setPeriod(Number(e.target.value))}>
              {Object.entries(PERIODS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
        )}
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>{budget ? 'Save changes' : 'Add budget'}</button>
        {budget && <button type="button" className="btn btn--danger btn--wide" onClick={remove}>Delete budget</button>}
      </form>
    </Dialog>
  )
}
