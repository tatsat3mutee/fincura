import { useState, type FormEvent } from 'react'
import { useSave } from '../lib/hooks'
import { todayISO } from '../lib/months'
import type { Bill, Household } from '../types'
import CategoryPicker from './CategoryPicker'
import Dialog from './Dialog'

export type BillDraft = Omit<Bill, 'id' | 'category_name' | 'category_icon' | 'category_color'>
export const EVERY: Record<number, string> = { 1: 'Every month', 2: 'Every 2 months', 3: 'Every 3 months', 6: 'Every 6 months', 12: 'Every year' }

interface Props {
  bill?: Partial<Bill>
  household: Household | null
  onClose: () => void
  onSave: (draft: BillDraft) => Promise<unknown>
  onDelete?: () => void
}

export default function BillForm({ bill, household, onClose, onSave, onDelete }: Props) {
  const [name, setName] = useState(bill?.name ?? '')
  const [amount, setAmount] = useState(bill?.amount ? String(bill.amount) : '')
  const [category, setCategory] = useState<number | null>(bill?.category_id ?? null)
  const [every, setEvery] = useState<Bill['every_months']>(bill?.every_months ?? 1)
  const [first, setFirst] = useState(bill?.first_due ?? todayISO())
  const [last, setLast] = useState(bill?.last_due ?? '')
  const [shared, setShared] = useState(bill?.visibility === 'shared')
  const { busy, error, setError, save } = useSave()

  function submit(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return setError('Give the bill a name.')
    if (!(Number(amount) > 0)) return setError('Enter an amount above 0.')
    if (!category) return setError('Pick a category.')
    save(() => onSave({
      name: name.trim(), amount: Number(amount), category_id: category, every_months: every,
      first_due: first, last_due: last || null, visibility: shared ? 'shared' : 'personal',
    }))
  }

  return (
    <Dialog title={bill?.id ? 'Edit bill' : 'Add a bill'} onClose={onClose}>
      <form className="form" onSubmit={submit} noValidate>
        <label className="field">Name
          <input className="input" value={name} maxLength={100} autoFocus={!bill?.id} data-first onChange={e => setName(e.target.value)} placeholder="Rent, scooter EMI, broadband" />
        </label>
        <div className="form form--two">
          <label className="field">Amount
            <input className="input" type="number" inputMode="decimal" min="0" step="0.01" value={amount} onChange={e => setAmount(e.target.value)} placeholder="18000" />
          </label>
          <label className="field">Repeats
            <select className="input" value={every} onChange={e => setEvery(Number(e.target.value) as Bill['every_months'])}>
              {Object.entries(EVERY).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label className="field">First due
            <input className="input" type="date" value={first} required onChange={e => setFirst(e.target.value)} />
          </label>
          <label className="field">Last due <small>For an EMI that ends. Leave empty if it goes on.</small>
            <input className="input" type="date" value={last} min={first} onChange={e => setLast(e.target.value)} />
          </label>
        </div>
        <CategoryPicker kind="expense" value={category} onChange={setCategory} />
        {household && (
          <label className="check">
            <input type="checkbox" checked={shared} onChange={e => setShared(e.target.checked)} />
            <span>When I pay it, share the expense with {household.name}.</span>
          </label>
        )}
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>{bill?.id ? 'Save changes' : 'Add bill'}</button>
        {onDelete && <button type="button" className="btn btn--danger btn--wide" onClick={onDelete}>Delete bill</button>}
      </form>
    </Dialog>
  )
}
