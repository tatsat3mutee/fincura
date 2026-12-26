import { encode } from 'uqr'

export interface PayRequest { upi: string; name: string; amount: number; note: string }

export const isUpiId = (v: string) => /^[A-Za-z0-9._-]{2,64}@[A-Za-z][A-Za-z0-9]{1,30}$/.test(v.trim())

/** The link UPI apps open. Money moves in the UPI app; Fincura only fills in the form. */
export function upiLink({ upi, name, amount, note }: PayRequest): string {
  const q = [['pa', upi], ['pn', name], ['am', amount.toFixed(2)], ['cu', 'INR'], ['tn', note.slice(0, 50)]]
  return 'upi://pay?' + q.map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&')
}

/** Everything after # stays in the browser, so the server never sees who owes what. */
export function payPageLink(p: PayRequest): string {
  const q = new URLSearchParams({ upi: p.upi, name: p.name, amount: String(p.amount), note: p.note })
  return `${window.location.origin}/pay#${q}`
}

export function readPayPage(hash: string): PayRequest | null {
  const q = new URLSearchParams(hash.replace(/^#/, ''))
  const upi = q.get('upi') ?? ''
  const amount = Math.round(Number(q.get('amount')) * 100) / 100
  if (!isUpiId(upi) || !(amount > 0) || amount > 100_000) return null
  return { upi, amount, name: (q.get('name') ?? '').slice(0, 60), note: (q.get('note') ?? '').slice(0, 80) }
}

/** SVG path for a QR code, one unit per module. */
export function qrPath(text: string): { size: number; path: string } {
  const { data, size } = encode(text, { ecc: 'M', border: 3 })
  let path = ''
  data.forEach((row, y) => row.forEach((on, x) => { if (on) path += `M${x} ${y}h1v1h-1z` }))
  return { size, path }
}

export const whatsappLink = (text: string) => `https://wa.me/?text=${encodeURIComponent(text)}`
