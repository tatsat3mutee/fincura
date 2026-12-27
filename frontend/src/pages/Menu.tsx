import { Link, useNavigate } from 'react-router-dom'
import Icon from '../components/Icon'
import { useAuth } from '../context/AuthContext'

const LINKS: [string, string, string, string][] = [
  ['/plan', 'plan', 'Plan', 'Your income and how to split it'],
  ['/budgets', 'budgets', 'Budgets', 'Limits for each category'],
  ['/goals', 'goals', 'Goals', 'Save for something'],
  ['/splits', 'splits', 'Splits', 'Who owes you, with UPI QR'],
  ['/reports', 'reports', 'Where it went', 'Categories and past months'],
  ['/import', 'import', 'Import a statement', 'PDF, Excel or CSV from your bank'],
  ['/household', 'home', 'Household', 'Share expenses at home'],
  ['/calculators', 'calculators', 'Calculators', 'FD, RD, PPF, SIP and more'],
  ['/invite', 'invite', 'Invite friends', 'Your invite link'],
  ['/settings', 'settings', 'Settings', 'Payday, UPI ID, your data'],
]

export default function Menu() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  return (
    <div className="sheet">
      <div className="sheet-head"><h1>More</h1><span className="quiet">Signed in as {user!.name}</span></div>
      <nav className="menu" aria-label="All pages">
        {LINKS.map(([to, icon, name, about]) => <Link key={to} to={to}><Icon name={icon} /><b>{name}</b><small>{about}</small></Link>)}
        <button onClick={() => logout().then(() => navigate('/login'))}><Icon name="signout" /><b>Sign out</b><small>On this device</small></button>
      </nav>
      <p className="quiet" style={{ marginTop: 24 }}><Link to="/privacy">Privacy</Link>, <Link to="/terms">Terms</Link></p>
    </div>
  )
}
