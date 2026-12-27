import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../api/client'
import { personText } from '../components/Calendar'
import { useAuth } from '../context/AuthContext'
import { forgetInvite } from '../lib/afterSignIn'
import { messageOf, useSave } from '../lib/hooks'
import { whatsappLink } from '../lib/upi'
import { useAppStore } from '../store/useAppStore'
import type { Household as H, HouseholdMember } from '../types'

export default function Household() {
  const { user } = useAuth()
  const { household: h, setHousehold, addToast, changed } = useAppStore()
  const [name, setName] = useState('')
  const [invited] = useState(new URLSearchParams(window.location.search).get('code') ?? '')
  const [code, setCode] = useState(invited)
  useEffect(forgetInvite, [])
  const make = useSave(), join = useSave()

  const submit = (s: ReturnType<typeof useSave>, path: string, body: object) => async (e: FormEvent) => {
    e.preventDefault()
    await s.save(async () => setHousehold(await api.post<H>(path, body)))
  }

  if (!h) {
    return (
      <div className="sheet">
        <h1>Household</h1>
        <p className="lede" style={{ marginTop: 10 }}>See home spending together. You choose which entries to share, and everything else stays yours alone.</p>
        {!invited && <section className="block">
          <h2>Start one</h2>
          <form className="form" style={{ maxWidth: 440 }} onSubmit={submit(make, '/household', { name })}>
            <label className="field">What do you call home?<input className="input" value={name} maxLength={100} required placeholder="Sharma home" onChange={e => setName(e.target.value)} /></label>
            <p className="error" role="alert">{make.error}</p>
            <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={make.busy}>Create household</button>
          </form>
        </section>}
        <section className="block">
          <h2>Join one</h2>
          <form className="form" style={{ maxWidth: 440 }} onSubmit={submit(join, '/household/join', { invite_code: code })}>
            <label className="field">Invite code <small>From the person who started it. Members can see your name and email.</small><input className="input" value={code} required autoCapitalize="characters" autoComplete="off" onChange={e => setCode(e.target.value)} /></label>
            <p className="error" role="alert">{join.error}</p>
            <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={join.busy}>Join household</button>
          </form>
        </section>
      </div>
    )
  }
  return <Manage h={h} me={user!.id} onChange={x => { setHousehold(x); changed() }} say={addToast} />
}

function Manage({ h, me, onChange, say }: {
  h: H; me: number; onChange: (h: H | null) => void; say: (type: 'success' | 'error', message: string) => void
}) {
  const owner = h.role === 'owner'
  const [name, setName] = useState(h.name)
  const [start, setStart] = useState(h.month_start_day)
  const settings = useSave()
  const invite = `Join ${h.name} on Fincura: ${window.location.origin}/household?code=${h.invite_code}`

  const act = async (work: () => Promise<H | void>, done: string) => {
    try { onChange((await work()) ?? null); say('success', done) } catch (e) { say('error', messageOf(e)) }
  }
  const remove = (m: HouseholdMember) =>
    confirm(`Remove ${m.name}? Their shared entries leave with them, and the invite code changes.`) &&
    act(() => api.del<H>(`/household/members/${m.id}`), `${m.name} removed`)
  const handOver = (m: HouseholdMember) =>
    confirm(`Make ${m.name} the owner? They will manage members and settings instead of you.`) &&
    act(() => api.post<H>('/household/transfer', { member_id: m.id }), `${m.name} is now the owner`)
  const leave = () =>
    confirm('Leave this household? Your shared entries become personal again, and others stop seeing them.') &&
    act(() => api.del<void>('/household/leave'), 'You left the household')

  return (
    <div className="sheet">
      <h1>{h.name}</h1>
      <section className="block">
        <h2>Invite someone</h2>
        <p className="code">{h.invite_code}</p>
        <div className="row" style={{ marginTop: 12 }}>
          <a className="btn btn--main" href={whatsappLink(invite)} target="_blank" rel="noreferrer">Send on WhatsApp</a>
          <button className="btn btn--line" onClick={() => navigator.clipboard.writeText(invite).then(() => say('success', 'Invite copied'), () => say('error', 'Could not copy. Select the code instead.'))}>Copy invite</button>
          {owner && <button className="link" onClick={() => act(() => api.post<H>('/household/invite-code', {}), 'New code made. The old one no longer works.')}>Make a new code</button>}
        </div>
      </section>
      <section className="block">
        <h2>Members</h2>
        {h.members.map((m, i) => (
          <div key={m.id} className="person">
            <span className="item-text"><b style={{ color: personText(i) }}>{m.name}{m.id === me && ' (you)'}</b><small>{m.email}{m.role === 'owner' && ', owner'}</small></span>
            {owner && m.id !== me && (
              <span className="row"><button className="link" onClick={() => handOver(m)}>Make owner</button><button className="link down" onClick={() => remove(m)}>Remove</button></span>
            )}
          </div>
        ))}
      </section>
      {owner && (
        <section className="block">
          <h2>Settings for everyone</h2>
          <form className="form" style={{ maxWidth: 440 }} onSubmit={async e => {
            e.preventDefault()
            if (await settings.save(async () => onChange(await api.put<H>('/household', { name, month_start_day: start })))) say('success', 'Household saved')
          }}>
            <label className="field">Name<input className="input" value={name} maxLength={100} required onChange={e => setName(e.target.value)} /></label>
            <label className="field">Home’s month starts on day <small>Separate from anyone’s payday.</small>
              <select className="input" value={start} onChange={e => setStart(Number(e.target.value))}>{Array.from({ length: 31 }, (_, i) => <option key={i}>{i + 1}</option>)}</select>
            </label>
            <p className="error" role="alert">{settings.error}</p>
            <button className="btn btn--main" style={{ justifySelf: 'start' }} disabled={settings.busy}>Save household</button>
          </form>
        </section>
      )}
      <section className="block">
        {owner && h.members.length > 1
          ? <p className="quiet">To leave, first make someone else the owner.</p>
          : <button className="btn btn--danger" onClick={leave}>{h.members.length === 1 ? 'Close household' : 'Leave household'}</button>}
      </section>
    </div>
  )
}
