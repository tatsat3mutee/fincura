import { useLoad } from '../lib/hooks'
import { whatsappLink } from '../lib/upi'
import { useAppStore } from '../store/useAppStore'

export default function Invite() {
  const addToast = useAppStore(s => s.addToast)
  const { data: ref, error } = useLoad<{ code: string }>('/referral/code')
  const { data: stats } = useLoad<{ total_referred: number }>('/referral/stats')
  const link = ref ? `${window.location.origin}/register?ref=${ref.code}` : ''
  const text = `I keep track of my spending on Fincura. The month starts on my payday and it shows what I can spend each day. ${link}`
  return (
    <div className="sheet">
      <h1>Invite friends</h1>
      <p className="lede" style={{ margin: '10px 0 20px' }}>To share expenses at home, send your household code instead. This link is for friends who want their own account.</p>
      {error && <p className="error">{error}</p>}
      {ref && (
        <>
          <p style={{ overflowWrap: 'anywhere' }}><b>{link}</b></p>
          <div className="row" style={{ marginTop: 14 }}>
            <a className="btn btn--main" href={whatsappLink(text)} target="_blank" rel="noreferrer">Send on WhatsApp</a>
            <button className="btn btn--line" onClick={() => navigator.clipboard.writeText(link).then(() => addToast('success', 'Link copied'), () => addToast('error', 'Could not copy'))}>Copy link</button>
          </div>
        </>
      )}
      {!!stats?.total_referred && <p className="quiet" style={{ marginTop: 16 }}>{stats.total_referred} joined with your link.</p>}
    </div>
  )
}
