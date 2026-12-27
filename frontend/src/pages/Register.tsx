import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { api, googleSignInUrl } from '../api/client'
import AuthPage from '../components/AuthPage'
import { useAuth } from '../context/AuthContext'
import { afterSignIn } from '../lib/afterSignIn'
import { useSave } from '../lib/hooks'
import type { User } from '../types'

export default function Register() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [consent, setConsent] = useState(false)
  const { busy, error, save } = useSave()
  if (user) return <Navigate to={afterSignIn()} replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    await save(async () => {
      const r = await api.post<{ access_token: string; user: User }>('/auth/register', { name, email, password, consent, ref: params.get('ref')?.slice(0, 8) || null })
      login(r.access_token, r.user)
      navigate(afterSignIn())
    })
  }
  return (
    <AuthPage title="Create an account" foot={<>Already have one? <Link to="/login">Sign in</Link></>}>
      <form className="form" onSubmit={submit}>
        <label className="field">Your name<input className="input" autoComplete="name" required maxLength={100} value={name} onChange={e => setName(e.target.value)} /></label>
        <label className="field">Email<input className="input" type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>
        <label className="field">Password <small>At least 8 characters</small><input className="input" type="password" autoComplete="new-password" required minLength={8} maxLength={72} value={password} onChange={e => setPassword(e.target.value)} /></label>
        <label className="check"><input type="checkbox" required checked={consent} onChange={e => setConsent(e.target.checked)} />
          <span>I am 18 or older, and I agree to the <Link to="/terms" target="_blank">terms</Link> and to Fincura storing what I enter, as the <Link to="/privacy" target="_blank">privacy notice</Link> explains.</span></label>
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>Create account</button>
      </form>
      {import.meta.env.VITE_GOOGLE_SIGN_IN !== 'off' && <><p className="auth-or">or</p><a className="btn btn--line btn--wide" style={{ marginTop: 16 }} href={googleSignInUrl}>Continue with Google</a></>}
    </AuthPage>
  )
}
