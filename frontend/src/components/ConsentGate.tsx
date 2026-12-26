import { Link } from 'react-router-dom'
import { useSave } from '../lib/hooks'
import Dialog from './Dialog'

/** For accounts made before the notice existed, by Google sign-in, or before it last changed. */
export default function ConsentGate({ onAgree, onSignOut }: { onAgree: () => Promise<unknown>; onSignOut: () => void }) {
  const { busy, error, save } = useSave()
  return (
    <Dialog title="How Fincura handles your data">
      <div className="stack">
        <p>Fincura stores your name, email and the money entries you add, so that it can show them back to you and to your household for the ones you share. It does not sell them, show ads, or connect to your bank.</p>
        <p>Read the full <Link to="/privacy" target="_blank">privacy notice</Link> and <Link to="/terms" target="_blank">terms</Link>. You can take your data out or delete your account in Settings at any time.</p>
        <p className="error" role="alert">{error}</p>
        <button className="btn btn--main btn--wide" data-first disabled={busy} onClick={() => save(onAgree)}>I am 18 or older and I agree</button>
        <button className="btn btn--line btn--wide" onClick={onSignOut}>Sign out</button>
      </div>
    </Dialog>
  )
}
