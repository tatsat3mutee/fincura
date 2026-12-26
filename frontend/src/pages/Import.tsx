import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { messageOf, useCategories, useMonth, useSave } from '../lib/hooks'
import { dayShort } from '../lib/months'
import { useAppStore } from '../store/useAppStore'
import type { ImportRow } from '../types'
import { formatCurrency, money } from '../types'

type Row = ImportRow & { keep: boolean }

export default function Import() {
  const { currency } = useMonth()
  const { addToast, changed } = useAppStore()
  const { categories } = useCategories()
  const [file, setFile] = useState<File | null>(null)
  const [password, setPassword] = useState('')
  const [locked, setLocked] = useState(false)
  const [rows, setRows] = useState<Row[] | null>(null)
  const [done, setDone] = useState(0)
  const read = useSave(), store = useSave()

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!file) return
    const form = new FormData()
    form.append('file', file)
    if (password) form.append('password', password)
    await read.save(async () => {
      try {
        const found = await api.postForm<ImportRow[]>('/import/preview', form)
        if (!found.length) throw new Error('We found no payments in this file. Try the statement as Excel or CSV from your bank’s website.')
        setRows(found.map(r => ({ ...r, keep: !r.repeat })))
        setPassword('')
      } catch (err) {
        const m = messageOf(err)
        if (m === 'password_required' || m === 'wrong_password') {
          setLocked(true)
          throw new Error(m === 'wrong_password' ? 'That password did not open the file.' : 'This file is locked. Enter the password your bank gave you for it.')
        }
        throw err
      }
    })
  }

  const kept = rows?.filter(r => r.keep) ?? []
  const change = (i: number, patch: Partial<Row>) => setRows(rs => rs!.map((r, j) => {
    if (j === i) return { ...r, ...patch }
    // Sorting one payee sorts the rest of that payee too
    const twin = patch.category_id && r.note && r.note === rs![i].note && r.type === rs![i].type
    return twin ? { ...r, category_id: patch.category_id! } : r
  }))

  async function confirm() {
    const body = { rows: kept.map(({ txn_date, type, amount, note, category_id }) => ({ txn_date, type, amount, note, category_id })) }
    if (await store.save(async () => setDone((await api.post<{ imported: number }>('/import/confirm', body)).imported))) {
      setRows(null); setFile(null); setLocked(false); changed()
      addToast('success', 'Statement added')
    }
  }

  if (!rows) {
    return (
      <div className="sheet">
        <h1>Import a statement</h1>
        {done > 0 && <p style={{ marginTop: 12 }}>{done} entries added. <Link to="/dashboard">Open your calendar</Link></p>}
        <p className="lede" style={{ margin: '10px 0 20px' }}>Download the statement from your bank, then add it here. Fincura reads it, sorts each payment, and keeps only what you tick. The file itself is not stored.</p>
        <form className="form" style={{ maxWidth: 480 }} onSubmit={submit}>
          <label className="field">Statement <small>PDF, Excel or CSV, up to 5 MB</small>
            <input className="input" style={{ paddingTop: 9 }} type="file" accept=".pdf,.csv,.xls,.xlsx" required onChange={e => { setFile(e.target.files?.[0] ?? null); setLocked(false); setPassword(''); read.setError('') }} />
          </label>
          {locked && <label className="field">File password <small>Often your date of birth or part of your PAN. It is used once and not stored.</small><input className="input" type="password" autoComplete="off" autoFocus value={password} onChange={e => setPassword(e.target.value)} /></label>}
          <p className="error" role="alert">{read.error}</p>
          <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={read.busy || !file}>{read.busy ? 'Reading the file' : 'Read statement'}</button>
        </form>
      </div>
    )
  }

  const repeats = rows.filter(r => r.repeat).length
  const out = kept.filter(r => r.type === 'expense').reduce((s, r) => s + r.amount, 0)
  const unsorted = kept.filter(r => r.category_from === 'none').length
  return (
    <div className="sheet">
      <div className="sheet-head">
        <h1>Check and add</h1>
        <button className="link" onClick={() => setRows(null)}>Use another file</button>
      </div>
      <p className="lede">
        {rows.length} payments found.{repeats > 0 && ` ${repeats} look like entries you already have, so they are not ticked.`}
        {unsorted > 0 && ` ${unsorted} could not be sorted and are under Other.`} Change one payee’s category and the rest follow. Next time Fincura remembers.
      </p>
      <div className="row" style={{ margin: '8px 0' }}>
        <button className="link" onClick={() => setRows(rs => rs!.map(r => ({ ...r, keep: true })))}>Tick all</button>
        <button className="link" onClick={() => setRows(rs => rs!.map(r => ({ ...r, keep: false })))}>Untick all</button>
      </div>
      <ul className="list">
        {rows.map((r, i) => (
          <li key={i} className="import-row" style={{ opacity: r.keep ? 1 : 0.65 }}>
            <input type="checkbox" checked={r.keep} aria-label={`Add ${r.note || 'payment'} of ${r.amount}`} onChange={e => change(i, { keep: e.target.checked })} />
            <span className="i-date quiet">{dayShort(r.txn_date)}</span>
            <input className="input i-note" style={{ minHeight: 40 }} value={r.note} maxLength={500} aria-label="What for" onChange={e => change(i, { note: e.target.value })} />
            <select className="input i-cat" style={{ minHeight: 40 }} value={r.category_id} aria-label={`Category for ${r.note}`} onChange={e => change(i, { category_id: Number(e.target.value) })}>
              {categories.filter(c => c.type === r.type || c.type === 'both').map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <span className={'i-amt item-amt' + (r.type === 'income' ? ' up' : '')}>{r.type === 'income' ? '+' : ''}{formatCurrency(r.amount, currency)}</span>
          </li>
        ))}
      </ul>
      <p className="error" role="alert" style={{ marginTop: 12 }}>{store.error}</p>
      <div className="row" style={{ marginTop: 16 }}>
        <button className="btn btn--main" disabled={!kept.length || store.busy} onClick={confirm}>Add {kept.length} entries</button>
        <span className="quiet">{money(out, currency)} of spending</span>
      </div>
    </div>
  )
}
