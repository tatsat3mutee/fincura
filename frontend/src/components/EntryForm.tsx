import { useState, type FormEvent } from 'react'
import { api } from '../api/client'
import { useSave } from '../lib/hooks'
import { todayISO } from '../lib/months'
import type { Household, Transaction } from '../types'
import CategoryPicker from './CategoryPicker'
import Dialog from './Dialog'

interface Props {
  entry?: Transaction | null
  day?: string
  household: Household | null
  shareFirst?: boolean
  onClose: () => void
  onSaved: (message: string) => void
  onDelete?: () => void
}

export default function EntryForm({ entry, day, household, shareFirst, onClose, onSaved, onDelete }: Props) {
  const [type, setType] = useState(entry?.type ?? 'expense')
  const [amount, setAmount] = useState(entry ? String(entry.amount) : '')
  const [category, setCategory] = useState<number | null>(entry?.category_id ?? null)
  const [note, setNote] = useState(entry?.note ?? '')
  const [date, setDate] = useState(entry?.txn_date ?? day ?? todayISO())
  const [shared, setShared] = useState(entry ? entry.visibility === 'shared' : !!shareFirst && !!household)
  const { busy, error, setError, save } = useSave()

  async function submit(e: FormEvent) {
    e.preventDefault()
    const value = Number(amount)
    if (!(value > 0)) return setError('Enter an amount above 0.')
    if (!category) return setError('Pick a category.')
    const body = {
      type, amount: value, category_id: category, note: note.trim() || null, txn_date: date,
      visibility: shared ? 'shared' : 'personal',
    }
    if (await save(() => entry ? api.put(`/transactions/${entry.id}`, body) : api.post('/transactions', body))) {
      onSaved(entry ? 'Changes saved' : type === 'income' ? 'Income added' : 'Expense added')
    }
  }

  return (
    <Dialog title={entry ? 'Edit entry' : 'Add an entry'} onClose={onClose}>
      <form className="form" onSubmit={submit} noValidate>
        <div className="seg" role="group" aria-label="Type">
          {(['expense', 'income'] as const).map(t => (
            <button key={t} type="button" aria-pressed={type === t}
              onClick={() => { if (t !== type) { setType(t); setCategory(null) } }}>
              {t === 'expense' ? 'Expense' : 'Income'}
            </button>
          ))}
        </div>
        <label className="field">Amount
          <input className="input input--money" type="number" inputMode="decimal" min="0" step="0.01" placeholder="0" data-first
            value={amount} onChange={e => setAmount(e.target.value)} autoFocus={!entry} />
        </label>
        <CategoryPicker kind={type} value={category} onChange={setCategory} />
        <div className="form form--two">
          <label className="field">What for
            <input className="input" value={note} maxLength={500} onChange={e => setNote(e.target.value)} placeholder={type === 'income' ? 'December salary' : 'Milk, auto, dinner'} />
          </label>
          <label className="field">Date
            <input className="input" type="date" value={date} required onChange={e => setDate(e.target.value)} />
          </label>
        </div>
        {household && (
          <label className="check">
            <input type="checkbox" checked={shared} onChange={e => setShared(e.target.checked)} />
            <span>Share with {household.name}. Everyone in the household will see this entry.</span>
          </label>
        )}
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>{entry ? 'Save changes' : type === 'income' ? 'Add income' : 'Add expense'}</button>
        {onDelete && <button type="button" className="btn btn--danger btn--wide" onClick={onDelete}>Delete entry</button>}
      </form>
    </Dialog>
  )
}
