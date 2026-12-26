import { Link } from 'react-router-dom'
import FincuraLogo from '../components/FincuraLogo'
import '../styles/auth.css'

const EMAIL = import.meta.env.VITE_CONTACT_EMAIL as string | undefined
const OPERATOR = (import.meta.env.VITE_OPERATOR_NAME as string | undefined) ?? 'Fincura'

function Contact() {
  return EMAIL ? <a href={`mailto:${EMAIL}`}>{EMAIL}</a> : <span>the contact address that will be added here before launch</span>
}

function Page({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <main className="legal">
      <Link className="brand" to="/"><FincuraLogo size={26} />Fincura</Link>
      <article className="sheet"><h1>{title}</h1><p className="quiet">December 2026</p>{children}</article>
    </main>
  )
}

export function Privacy() {
  return (
    <Page title="Privacy notice">
      <h2>What we store</h2>
      <ul>
        <li>Your name, email and a scrambled form of your password. With Google sign-in, your Google account number instead of a password.</li>
        <li>What you add: entries, bills, budgets, goals, splits with the names you type, planned income, payday and UPI ID.</li>
        <li>When you agreed to this notice.</li>
      </ul>
      <p style={{ marginTop: 10 }}>When you import a statement, we read it once to list the payments. The file and its password are not stored. We do not connect to your bank, read your SMS, or ask for card numbers or UPI PINs.</p>
      <h2>Why</h2>
      <p>To show your money back to you, share the entries you choose with your household, and send emails you need, such as a password reset. We rely on your consent. We do not sell your data, show ads, offer loans, or pass your spending to lenders.</p>
      <h2>Who can see it</h2>
      <ul>
        <li>People in your household see your name, email, and only the entries you share.</li>
        <li>Companies that run the service for us: Render (servers), Neon (database), Resend (email), Google (only if you sign in with it), and Sentry (error reports, without your entries), where these are switched on. Some of them store data outside India.</li>
        <li>Authorities, when the law requires it.</li>
      </ul>
      <h2>How long</h2>
      <p>Until you delete an entry or your account. Deleting your account removes your data from the live database straight away. Copies in backups go when those backups expire.</p>
      <h2>What you can do</h2>
      <ul>
        <li>See and correct your data in the app.</li>
        <li>Take a full copy in Settings, under “Your data”.</li>
        <li>Withdraw consent and erase everything in Settings, under “Delete account”.</li>
        <li>Name someone to act for you if you die or cannot, by writing to us.</li>
        <li>Complain to us, and then to the Data Protection Board of India if we do not put it right.</li>
      </ul>
      <h2>If something goes wrong</h2>
      <p>If your data is exposed, we will tell you and the Data Protection Board what happened, what it means for you, and what to do.</p>
      <h2>Contact</h2>
      <p>{OPERATOR} is responsible for your data. Write to <Contact /> for any request or complaint.</p>
      <p>Fincura is for people aged 18 and over. Sign-in uses one cookie that is needed for it to work. There are no tracking cookies.</p>
    </Page>
  )
}

export function Terms() {
  return (
    <Page title="Terms">
      <h2>What Fincura is</h2>
      <p>A place to write down and plan your money. It is not a bank, a lender, a payment app, or a financial adviser. Nothing in it is advice to buy or invest.</p>
      <h2>Payments between people</h2>
      <p>Splits can make a UPI QR code or link with your UPI ID. The payment happens in the payer’s UPI app and goes straight to you. Fincura does not handle it, cannot see it, and cannot reverse it. Always check the name in your UPI app before you pay.</p>
      <h2>Your part</h2>
      <ul>
        <li>Be 18 or older, and keep your password to yourself.</li>
        <li>Check imported statements before you save them. Reading them is not always perfect.</li>
        <li>Do not use Fincura to harm others, break the law, or get into accounts that are not yours.</li>
      </ul>
      <h2>Our part</h2>
      <p>Fincura is free while it is in early access. If that changes we will tell you first, and you will be able to take your data out. We work to keep it running and correct, but we cannot promise it will never fail, so keep your bank’s own statements as the record.</p>
      <h2>Ending it</h2>
      <p>Delete your account whenever you like. We may close accounts that break these terms.</p>
      <h2>Law and contact</h2>
      <p>Indian law applies. Questions go to <Contact />.</p>
    </Page>
  )
}
