import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import Dialog from '../components/Dialog'
import UpiQr from '../components/UpiQr'
import { useAuth } from '../context/AuthContext'
import { messageOf, useLoad, useSave } from '../lib/hooks'
import { payPageLink, whatsappLink, type PayRequest } from '../lib/upi'
import { useAppStore } from '../store/useAppStore'
import type { Split, SplitMember } from '../types'
import { formatCurrency, money } from '../types'

export default function Splits() {
  const { user } = useAuth()
  const { addToast, changed } = useAppStore()
  const { data: splits, error } = useLoad<Split[]>('/splits')
  const [adding, setAdding] = useState(false)
  const [asking, setAsking] = useState<{ split: Split; member: SplitMember } | null>(null)
  const currency = user!.currency
  const owed = splits?.flatMap(s => s.members).filter(m => !m.paid).reduce((s, m) => s + m.share_amount, 0) ?? 0
  const run = (work: Promise<unknown>) => work.then(changed).catch(e => addToast('error', messageOf(e)))

  return (
    <div className="sheet">
      <div className="sheet-head">
        <h1>Splits</h1>
        {owed > 0 && <p><b>{money(owed, currency)}</b> to come back to you</p>}
        <button className="btn btn--main" onClick={() => setAdding(true)}>Split a bill</button>
      </div>
      {error && <p className="empty">{error}</p>}
      {splits?.length === 0 && <p className="empty">Paid for everyone? Add the bill, and send each person their share with a UPI QR code on WhatsApp.</p>}
      {splits?.map(s => {
        const mine = s.total_amount - s.members.reduce((t, m) => t + m.share_amount, 0)
        return (
          <section key={s.id} className="block">
            <div className="budget-top">
              <h2>{s.title}</h2>
              <button className="link down" aria-label={`Delete ${s.title}`} onClick={() => confirm(`Delete ${s.title}?`) && run(api.del(`/splits/${s.id}`))}>Delete</button>
            </div>
            <p className="quiet">{formatCurrency(s.total_amount, currency)} in all{mine > 0.005 && `, your share ${formatCurrency(mine, currency)}`}</p>
            {s.members.map(m => (
              <div key={m.id} className="person">
                <span className="item-text"><b>{m.name}</b><small>{formatCurrency(m.share_amount, currency)}{m.paid && ', paid'}</small></span>
                <span className="row">
                  {!m.paid && currency === 'INR' && <button className="btn btn--line" onClick={() => setAsking({ split: s, member: m })}>Ask</button>}
                  <button className={m.paid ? 'link' : 'btn btn--main'} onClick={() => run(api.patch(`/splits/${s.id}/members/${m.id}/paid`, {}))}>{m.paid ? 'Undo' : 'Mark paid'}</button>
                </span>
              </div>
            ))}
          </section>
        )
      })}
      {adding && <SplitForm currency={currency} onClose={() => setAdding(false)} onSaved={() => { setAdding(false); changed() }} />}
      {asking && (
        <Dialog title={`Ask ${asking.member.name}`} onClose={() => setAsking(null)}>
          {user!.upi_id
            ? <Ask request={{ upi: user!.upi_id, name: user!.name, amount: asking.member.share_amount, note: asking.split.title }} to={asking.member.name} />
            : <p><Link to="/settings">Add your UPI ID in settings</Link>, then come back to send a QR code.</p>}
        </Dialog>
      )}
    </div>
  )
}

function Ask({ request: r, to }: { request: PayRequest; to: string }) {
  const { addToast } = useAppStore()
  const link = payPageLink(r)
  const text = `Hi ${to}, your share for ${r.note} is ${formatCurrency(r.amount)}. Pay me by UPI: ${link}`
  return (
    <div className="stack" style={{ justifyItems: 'center', textAlign: 'center' }}>
      <UpiQr request={r} />
      <p><b className="num" style={{ fontSize: '2rem' }}>{formatCurrency(r.amount)}</b><br /><span className="quiet">to {r.upi}</span></p>
      <a className="btn btn--main btn--wide" href={whatsappLink(text)} target="_blank" rel="noreferrer">Send on WhatsApp</a>
      <button className="btn btn--line btn--wide" onClick={() => navigator.clipboard.writeText(text).then(() => addToast('success', 'Message copied'), () => addToast('error', 'Could not copy'))}>Copy message</button>
      <p className="quiet">The money goes straight to your bank. Mark it paid here once it arrives.</p>
    </div>
  )
}

function SplitForm({ currency, onClose, onSaved }: { currency: string; onClose: () => void; onSaved: () => void }) {
  const [title, setTitle] = useState('')
  const [total, setTotal] = useState('')
  const [names, setNames] = useState('')
  const [even, setEven] = useState(true)
  const [shares, setShares] = useState<Record<string, string>>({})
  const { busy, error, setError, save } = useSave()

  const people = [...new Set(names.split(/[,\n]/).map(n => n.trim()).filter(Boolean))]
  const bill = Number(total) || 0
  const each = people.length ? Math.floor(bill / (people.length + 1) * 100) / 100 : 0
  const shareOf = (n: string) => (even ? each : Number(shares[n]) || 0)
  const mine = bill - people.reduce((s, n) => s + shareOf(n), 0)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!title.trim()) return setError('Say what the bill was for.')
    if (!(bill > 0)) return setError('Enter the bill amount.')
    if (!people.length) return setError('Add at least one name.')
    if (people.some(n => !(shareOf(n) > 0))) return setError('Give everyone a share above 0.')
    if (mine < -0.005) return setError('The shares add up to more than the bill.')
    if (await save(() => api.post('/splits', { title: title.trim(), total_amount: bill, members: people.map(n => ({ name: n, share_amount: shareOf(n) })) }))) onSaved()
  }

  return (
    <Dialog title="Split a bill" onClose={onClose}>
      <form className="form" onSubmit={submit} noValidate>
        <label className="field">What for<input className="input" data-first autoFocus value={title} maxLength={100} onChange={e => setTitle(e.target.value)} placeholder="Dinner at Karim’s" /></label>
        <label className="field">Total bill<input className="input input--money" type="number" inputMode="decimal" min="0" step="0.01" value={total} onChange={e => setTotal(e.target.value)} placeholder="0" /></label>
        <label className="field">Who owes you <small>Names, with commas between them. Leave yourself out.</small><input className="input" value={names} onChange={e => setNames(e.target.value)} placeholder="Ravi, Meera, Sam" /></label>
        <div className="seg" role="group" aria-label="How to split"><button type="button" aria-pressed={even} onClick={() => setEven(true)}>Equally</button><button type="button" aria-pressed={!even} onClick={() => setEven(false)}>By amount</button></div>
        {people.length > 0 && bill > 0 && (
          <div>
            {people.map(n => (
              <div key={n} className="person"><span>{n}</span>{even ? <b>{formatCurrency(each, currency)}</b> : <input className="input" style={{ width: 120 }} type="number" inputMode="decimal" min="0" step="0.01" aria-label={`Share for ${n}`} value={shares[n] ?? ''} onChange={e => setShares(s => ({ ...s, [n]: e.target.value }))} />}</div>
            ))}
            <div className="person"><span>You</span><b className={mine < -0.005 ? 'down' : ''}>{formatCurrency(mine, currency)}</b></div>
          </div>
        )}
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>Save split</button>
      </form>
    </Dialog>
  )
}
