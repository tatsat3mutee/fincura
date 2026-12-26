import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import AuthPage from '../components/AuthPage'
import { useSave } from '../lib/hooks'

export function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const { busy, error, save } = useSave()
  return (
    <AuthPage title="Reset your password" foot={<Link to="/login">Back to sign in</Link>}>
      {sent ? <p style={{ marginTop: 10 }}>If {email} has an account, a link is on its way. It works for one hour. Check spam if you do not see it.</p> : (
        <form className="form" onSubmit={async (e: FormEvent) => { e.preventDefault(); if (await save(() => api.post('/auth/forgot-password', { email }))) setSent(true) }}>
          <label className="field">Email<input className="input" type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>
          <p className="error" role="alert">{error}</p>
          <button className="btn btn--main btn--wide" disabled={busy}>Send reset link</button>
        </form>
      )}
    </AuthPage>
  )
}

export function ResetPassword() {
  const [params] = useSearchParams()
  const [token] = useState(params.get('token') ?? '')
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const { busy, error, save } = useSave()
  return (
    <AuthPage title="Choose a new password" foot={<Link to="/forgot-password">Send a new link</Link>}>
      <form className="form" onSubmit={async (e: FormEvent) => { e.preventDefault(); if (await save(() => api.post('/auth/reset-password', { token, password }))) navigate('/login?reset=1') }}>
        <label className="field">New password <small>At least 8 characters. Other devices will be signed out.</small><input className="input" type="password" autoComplete="new-password" required minLength={8} maxLength={72} value={password} onChange={e => setPassword(e.target.value)} /></label>
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy || !token}>Save password</button>
      </form>
    </AuthPage>
  )
}
