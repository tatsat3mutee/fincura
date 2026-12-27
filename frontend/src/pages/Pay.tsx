import { Link } from 'react-router-dom'
import FincuraLogo from '../components/FincuraLogo'
import UpiQr from '../components/UpiQr'
import { readPayPage, upiLink } from '../lib/upi'
import { formatCurrency } from '../types'
import { useAppStore } from '../store/useAppStore'

/** What a friend sees after tapping the link in a split message. Needs no account and calls no server. */
export default function Pay() {
  const r = readPayPage(window.location.hash)
  const addToast = useAppStore(s => s.addToast)
  return (
    <main className="auth">
      <Link className="brand" to="/"><FincuraLogo size={26} />Fincura</Link>
      <div className="sheet">
        {!r ? (
          <><h1>This link is not complete</h1><p style={{ marginTop: 10 }}>Ask the person who sent it to share it again.</p></>
        ) : (
          <div className="stack" style={{ justifyItems: 'center', textAlign: 'center' }}>
            <h1>{formatCurrency(r.amount)}</h1>
            <p>{r.note && <>for {r.note}<br /></>}to <b>{r.name || r.upi}</b></p>
            <UpiQr request={r} />
            <a className="btn btn--main btn--wide" href={upiLink(r)}>Open a UPI app</a>
            <button className="btn btn--line btn--wide" onClick={() => navigator.clipboard.writeText(r.upi).then(() => addToast('success', 'UPI ID copied'), () => addToast('error', 'Could not copy'))}>Copy {r.upi}</button>
            <p className="quiet">Anyone can make a link like this. Pay only if you know the person, and check that the name in your UPI app matches. If the button does not open an app, scan the code or paste the UPI ID.</p>
          </div>
        )}
      </div>
    </main>
  )
}
