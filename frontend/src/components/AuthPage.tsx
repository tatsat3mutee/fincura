import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import FincuraLogo from './FincuraLogo'
import '../styles/auth.css'

export default function AuthPage({ title, children, foot }: { title: string; children: ReactNode; foot?: ReactNode }) {
  return (
    <main className="auth">
      <Link className="brand" to="/"><FincuraLogo size={26} />Fincura</Link>
      <div className="sheet"><h1>{title}</h1>{children}</div>
      {foot && <p className="auth-foot">{foot}</p>}
    </main>
  )
}
