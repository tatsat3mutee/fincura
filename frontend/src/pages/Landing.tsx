import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import Calendar from '../components/Calendar'
import FincuraLogo from '../components/FincuraLogo'
import MonthSummary from '../components/MonthSummary'
import { useAuth } from '../context/AuthContext'
import { monthOf, monthRange, monthYear, todayISO } from '../lib/months'
import { sampleMonth } from '../lib/sampleMonth'
import '../styles/calendar.css'
import '../styles/landing.css'

const FEATURES: [string, string][] = [
  ['Type it the way you say it', '“auto 120”, “chai 20 kal”, “rent 18k”. Fincura works out the amount, the day and the category, and remembers when you correct it.'],
  ['Bills are kept aside', 'Rent, EMIs and school fees sit on the calendar. Your daily amount already leaves room for them.'],
  ['Share home, keep the rest', 'You pick which entries your household sees. Shared budgets count only those. Everything else stays yours.'],
  ['Bring in your bank statement', 'Add the PDF, Excel or CSV. Each payment gets a category, and ones you already added are set aside.'],
  ['Get paid back', 'Split a bill and send each person a UPI QR code on WhatsApp. The money goes straight to your bank.'],
  ['Leave whenever you like', 'Take everything out as a file, or delete your account yourself. No email to support needed.'],
]

const QUESTIONS: [string, string][] = [
  ['Do you connect to my bank or read my SMS?', 'No. You type entries or add a statement yourself. Fincura never asks for a bank password, card number or UPI PIN.'],
  ['Will you sell my data or offer me a loan?', 'No. There are no ads and no loan offers, and your spending is not passed to lenders.'],
  ['What does it cost?', 'It is free during early access. If that changes, you will hear before it does, and you can take your data with you.'],
  ['My salary comes on the last working day. Does that work?', 'Pick the 31st and shorter months start on their last day. If the date moves around, choose the earliest day it usually lands.'],
]

export default function Landing() {
  const { user, loading } = useAuth()
  const today = todayISO()
  const [payday, setPayday] = useState(7)
  const [day, setDay] = useState(today)
  if (!loading && user) return <Navigate to="/dashboard" replace />

  const month = monthOf(today, payday)
  return (
    <div className="landing">
      <header className="top-bar">
        <span className="brand"><FincuraLogo size={28} />Fincura</span>
        <nav className="row" style={{ marginLeft: 'auto' }}><Link className="link" to="/login">Sign in</Link></nav>
      </header>

      <main>
        <section className="hero">
          <div className="hero-words">
            <h1>Your month starts on payday. So should your budget.</h1>
            <p>Fincura is a wall calendar for your money. It shows what you can spend each day until your next salary, after rent and EMIs.</p>
            <Link className="btn btn--main" to="/register">Start your calendar</Link>
            <p className="hero-small">Free in early access. No bank login, no SMS access.</p>
            <div className="hero-pay">
              <label htmlFor="payday">When does your salary come? Day {payday}</label>
              <input id="payday" type="range" min={1} max={31} value={payday} onChange={e => { setPayday(Number(e.target.value)); setDay(today) }} />
              <output htmlFor="payday">{monthYear(month)} is {monthRange(month, payday)}</output>
            </div>
            <MonthSummary sheet={sampleMonth(today, payday)} currency="INR" />
          </div>
          <div>
            <Calendar sheet={sampleMonth(today, payday)} currency="INR" owner="Sample month" selected={day} onSelect={setDay} onMonth={() => {}} />
          </div>
        </section>

        <section className="sheet">
          <h2>What it does</h2>
          <dl className="features">{FEATURES.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
          <div className="block">
            <h2>Fair questions</h2>
            <dl className="features">{QUESTIONS.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
          </div>
          <br /><Link className="btn btn--main" style={{ marginTop: 20 }} to="/register">Start your calendar</Link>
        </section>
      </main>
      <footer className="row"><Link className="link" to="/privacy">Privacy</Link><Link className="link" to="/terms">Terms</Link></footer>
    </div>
  )
}
