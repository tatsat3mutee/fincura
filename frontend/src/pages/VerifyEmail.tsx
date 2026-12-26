import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import AuthPage from '../components/AuthPage'
import { useAuth } from '../context/AuthContext'
import { messageOf, useSave } from '../lib/hooks'
import type { User } from '../types'

export default function VerifyEmail() {
  const { user, setUser } = useAuth()
  const [params] = useSearchParams()
  const token = params.get('token')
  const [state, setState] = useState<'checking' | 'done' | 'failed'>(token ? 'checking' : 'failed')
  const [why, setWhy] = useState(token ? '' : 'This link is not complete.')
  const [email, setEmail] = useState(user?.email ?? '')
  const [sent, setSent] = useState(false)
  const { busy, error, save } = useSave()
  const asked = useRef(false)

  useEffect(() => {
    if (!token || asked.current) return
    asked.current = true // a second call would find the link already used
    api.post(`/auth/verify-email?token=${encodeURIComponent(token)}`, {})
      .then(() => setState('done')).catch(e => { setWhy(messageOf(e)); setState('failed') })
  }, [token])
  useEffect(() => {
    if (state === 'done' && user && !user.email_verified) api.get<User>('/auth/me').then(setUser).catch(() => {})
  }, [state, user, setUser])

  return (
    <AuthPage title={state === 'done' ? 'Email verified' : state === 'checking' ? 'Checking your link' : 'Verify your email'} foot={<Link to="/dashboard">Open Fincura</Link>}>
      {state === 'done' && <p style={{ marginTop: 8 }}>Thank you. You can close this page.</p>}
      {state === 'failed' && (sent ? <p style={{ marginTop: 8 }}>If that address has an unverified account, a new link is on its way.</p> : (
        <form className="form" onSubmit={async (e: FormEvent) => { e.preventDefault(); if (await save(() => api.post('/auth/resend-verification-public', { email }))) setSent(true) }}>
          <p>{why} Send yourself a new one.</p>
          <label className="field">Email<input className="input" type="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>
          <p className="error" role="alert">{error}</p>
          <button className="btn btn--main btn--wide" disabled={busy}>Send a new link</button>
        </form>
      ))}
    </AuthPage>
  )
}
