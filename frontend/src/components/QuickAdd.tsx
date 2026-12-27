import { useEffect, useRef, useState, type FormEvent } from 'react'
import { dayShort } from '../lib/months'
import { parseQuick, type QuickEntry } from '../lib/quickAdd'
import type { Category } from '../types'
import { formatCurrency } from '../types'

interface Props {
  day: string
  today: string
  currency: string
  categories: Category[]
  sharedWith?: string
  /** Ask the server which category a line belongs to. */
  suggest: (note: string, type: 'expense' | 'income') => Promise<number | null>
  onAdd: (entry: QuickEntry, categoryId: number) => Promise<boolean>
  onForm: () => void
}

/** One line, the way people say it: "auto 120", "chai 20 kal". The phone keyboard's mic works here too. */
export default function QuickAdd({ day, today, currency, categories, sharedWith, suggest, onAdd, onForm }: Props) {
  const [text, setText] = useState('')
  const [picked, setPicked] = useState<number | null>(null)
  const [guess, setGuess] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [hint, setHint] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const entry = parseQuick(text, day, today)
  const note = entry?.note ?? ''
  const type = entry?.type ?? 'expense'
  const options = categories.filter(c => c.type === type || c.type === 'both')
  const other = options.find(c => c.name === 'Other')?.id ?? options[0]?.id ?? null
  const chosen = [picked, guess].find(id => options.some(c => c.id === id)) ?? other

  useEffect(() => {
    if (!note) { setGuess(null); return }
    let stale = false
    const timer = setTimeout(() => suggest(note, type).then(id => { if (!stale) setGuess(id) }), 250)
    return () => { stale = true; clearTimeout(timer) }
  }, [note, type, suggest])

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!entry) { setHint(text.trim() ? 'Add the amount too, like “auto 120”.' : 'Type what it was and how much, like “auto 120”.'); return input.current?.focus() }
    setBusy(true)
    // Enter can beat the suggestion, so ask again rather than file it under Other
    const category = picked ?? (note ? await suggest(note, type) : null) ?? other
    if (category !== null && await onAdd(entry, category)) { setText(''); setPicked(null); setGuess(null); setHint('') }
    setBusy(false)
    input.current?.focus()
  }

  return (
    <form className="quick" onSubmit={submit}>
      <label className="field" htmlFor="quick">Add what you spent</label>
      <div className="quick-line">
        <input id="quick" ref={input} className="input" value={text} placeholder="auto 120" autoComplete="off" enterKeyHint="done"
          onChange={e => { setText(e.target.value); setHint(''); setPicked(null) }} />
        <button className="btn btn--main" disabled={busy}>Add</button>
      </div>
      <div className="quick-read" aria-live="polite">
        {entry ? (
          <>
            {type === 'income' ? 'Income of ' : ''}{formatCurrency(entry.amount, currency)} on {entry.day === today ? 'today' : dayShort(entry.day)}, in{' '}
            <select aria-label="Category" value={chosen ?? ''} onChange={e => setPicked(Number(e.target.value))}>
              {options.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            {sharedWith && <>, shared with {sharedWith}</>}
          </>
        ) : <span className="quiet">{hint || 'You can add “kal” for yesterday, or “+” for money in.'}</span>}
      </div>
      <button type="button" className="link" style={{ justifySelf: 'start' }} onClick={onForm}>Use the full form</button>
    </form>
  )
}
