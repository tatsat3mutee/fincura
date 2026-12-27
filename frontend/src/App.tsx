import { lazy, Suspense, useEffect, useState, type ReactNode } from 'react'
import { BrowserRouter, Link, Navigate, NavLink, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { api, pingBackend } from './api/client'
import ConsentGate from './components/ConsentGate'
import FincuraLogo from './components/FincuraLogo'
import Icon from './components/Icon'
import InstallBanner from './components/InstallBanner'
import ScopeSwitch from './components/ScopeSwitch'
import { ToastContainer } from './components/ToastContainer'
import { AuthProvider, useAuth } from './context/AuthContext'
import { keepInvite } from './lib/afterSignIn'
import { forgetCategories, messageOf } from './lib/hooks'
import { moveOldPlans } from './lib/oldPlans'
import EntryEditor from './pages/EntryEditor'
import Home from './pages/Home'
import Landing from './pages/Landing'
import Login from './pages/Login'
import { useAppStore } from './store/useAppStore'
import type { Household as H, User } from './types'
import './styles/app.css'

const Bills = lazy(() => import('./pages/Bills'))
const Budgets = lazy(() => import('./pages/Budgets'))
const Calculators = lazy(() => import('./pages/Calculators'))
const Entries = lazy(() => import('./pages/Entries'))
const Goals = lazy(() => import('./pages/Goals'))
const Household = lazy(() => import('./pages/Household'))
const Import = lazy(() => import('./pages/Import'))
const Invite = lazy(() => import('./pages/Invite'))
const Menu = lazy(() => import('./pages/Menu'))
const OAuthCallback = lazy(() => import('./pages/OAuthCallback'))
const Pay = lazy(() => import('./pages/Pay'))
const Plan = lazy(() => import('./pages/Plan'))
const Register = lazy(() => import('./pages/Register'))
const Reports = lazy(() => import('./pages/Reports'))
const Settings = lazy(() => import('./pages/Settings'))
const Splits = lazy(() => import('./pages/Splits'))
const VerifyEmail = lazy(() => import('./pages/VerifyEmail'))
const Privacy = lazy(() => import('./pages/Legal').then(m => ({ default: m.Privacy })))
const Terms = lazy(() => import('./pages/Legal').then(m => ({ default: m.Terms })))
const ForgotPassword = lazy(() => import('./pages/ResetPassword').then(m => ({ default: m.ForgotPassword })))
const ResetPassword = lazy(() => import('./pages/ResetPassword').then(m => ({ default: m.ResetPassword })))

const TOP: [string, string][] = [
  ['/dashboard', 'Calendar'], ['/entries', 'Entries'], ['/bills', 'Bills'], ['/budgets', 'Budgets'],
  ['/goals', 'Goals'], ['/splits', 'Splits'], ['/menu', 'More'],
]
/** Pages where the Mine/Home switch changes what is shown. */
const SHARED = ['/dashboard', '/entries', '/budgets', '/reports']

const waiting = <p className="app-loading">Loading</p>

function Frame() {
  const { user, setUser, logout } = useAuth()
  const { household, setHousehold, scope, setScope, adding, setAdding, addToast, changed } = useAppStore()
  const { pathname } = useLocation()
  const [resent, setResent] = useState(false)
  const id = user!.id

  useEffect(() => {
    forgetCategories()
    // 404 only means "not in a household"
    api.get<H>('/household/me').then(setHousehold).catch(() => setHousehold(null))
    moveOldPlans(id).then(moved => { if (moved) changed() })
    return () => setHousehold(null)
  }, [id, setHousehold, changed])
  useEffect(() => { window.scrollTo(0, 0) }, [pathname]) // braces: newer browsers return a promise here

  return (
    <div className="app">
      <header className="top-bar">
        <Link className="brand" to="/dashboard"><FincuraLogo size={26} />Fincura</Link>
        {SHARED.includes(pathname) && <ScopeSwitch household={household} scope={scope} onChange={setScope} />}
        <nav className="top-nav" aria-label="Main">{TOP.map(([to, name]) => <NavLink key={to} to={to}>{name}</NavLink>)}</nav>
      </header>
      {!user!.email_verified && pathname === '/dashboard' && (
        <div className="notice">
          <span>Verify your email so you can get back in if you forget your password.</span>
          <button className="link" disabled={resent} onClick={() => api.post('/auth/resend-verification', {}).then(() => setResent(true)).catch(e => addToast('error', messageOf(e)))}>
            {resent ? 'Link sent' : 'Send the link again'}
          </button>
        </div>
      )}
      <InstallBanner />
      <main><Suspense fallback={waiting}><Outlet /></Suspense></main>
      <nav className="tab-bar" aria-label="Main">
        <NavLink to="/dashboard"><Icon name="calendar" />Calendar</NavLink>
        <NavLink to="/entries"><Icon name="entries" />Entries</NavLink>
        <button className="tab-add" onClick={() => setAdding(true)} aria-label="Add an entry"><span><Icon name="plus" /></span></button>
        <NavLink to="/bills"><Icon name="bills" />Bills</NavLink>
        <NavLink to="/menu"><Icon name="more" />More</NavLink>
      </nav>
      {adding && <EntryEditor onClose={() => setAdding(false)} />}
      {user!.needs_consent && <ConsentGate onAgree={async () => setUser(await api.post<User>('/auth/consent', {}))} onSignOut={logout} />}
    </div>
  )
}

function Private() {
  const { user, loading } = useAuth()
  const { pathname, search } = useLocation()
  if (loading) return waiting
  if (user) return <Frame />
  keepInvite(pathname, search)
  return <Navigate to="/login" replace />
}

/** Free hosting sleeps. Say so rather than look broken. */
function WakeUp({ children }: { children: ReactNode }) {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    if (!import.meta.env.VITE_API_URL) return
    const timer = setTimeout(() => setSlow(true), 2500)
    pingBackend().then(() => { clearTimeout(timer); setSlow(false) })
    return () => clearTimeout(timer)
  }, [])
  return <>{slow && <p className="notice" role="status" style={{ justifyContent: 'center', margin: 0 }}>Starting up. This can take half a minute.</p>}{children}</>
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <WakeUp>
          <Suspense fallback={waiting}>
            <Routes>
              <Route path="/" element={<Landing />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />
              <Route path="/verify-email" element={<VerifyEmail />} />
              <Route path="/oauth-callback" element={<OAuthCallback />} />
              <Route path="/privacy" element={<Privacy />} />
              <Route path="/terms" element={<Terms />} />
              <Route path="/pay" element={<Pay />} />
              <Route element={<Private />}>
                <Route path="/dashboard" element={<Home />} />
                <Route path="/entries" element={<Entries />} />
                <Route path="/bills" element={<Bills />} />
                <Route path="/budgets" element={<Budgets />} />
                <Route path="/plan" element={<Plan />} />
                <Route path="/goals" element={<Goals />} />
                <Route path="/splits" element={<Splits />} />
                <Route path="/reports" element={<Reports />} />
                <Route path="/import" element={<Import />} />
                <Route path="/household" element={<Household />} />
                <Route path="/calculators" element={<Calculators />} />
                <Route path="/invite" element={<Invite />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="/menu" element={<Menu />} />
              </Route>
              {/* Addresses people may have saved from the earlier version */}
              <Route path="/transactions" element={<Navigate to="/entries" replace />} />
              <Route path="/income" element={<Navigate to="/plan" replace />} />
              <Route path="/profile" element={<Navigate to="/settings" replace />} />
              <Route path="/referral" element={<Navigate to="/invite" replace />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Suspense>
        </WakeUp>
        <ToastContainer />
      </AuthProvider>
    </BrowserRouter>
  )
}
