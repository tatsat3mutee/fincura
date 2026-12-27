import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { api, googleSignInUrl } from '../api/client'
import AuthPage from '../components/AuthPage'
import { useAuth } from '../context/AuthContext'
import { afterSignIn } from '../lib/afterSignIn'
import { useSave } from '../lib/hooks'
import type { User } from '../types'

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const { busy, error, save } = useSave()
  if (user) return <Navigate to={afterSignIn()} replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    await save(async () => {
      const r = await api.post<{ access_token: string; user: User }>('/auth/login', { email, password })
      login(r.access_token, r.user)
      navigate(afterSignIn())
    })
  }
  return (
    <AuthPage title="Sign in" foot={<>New here? <Link to="/register">Create an account</Link></>}>
      {params.get('error') && !error && <p className="error" role="alert">Google sign-in did not finish. Try again, or use your email.</p>}
      {params.get('reset') && <p>Your password is changed. Sign in with the new one.</p>}
      <form className="form" onSubmit={submit}>
        <label className="field">Email<input className="input" type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>
        <label className="field">Password<input className="input" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} /></label>
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" disabled={busy}>Sign in</button>
        <Link className="link" to="/forgot-password">Forgot password?</Link>
      </form>
      {import.meta.env.VITE_GOOGLE_SIGN_IN !== 'off' && <><p className="auth-or">or</p><a className="btn btn--line btn--wide" style={{ marginTop: 16 }} href={googleSignInUrl}>Continue with Google</a></>}
    </AuthPage>
  )
}
