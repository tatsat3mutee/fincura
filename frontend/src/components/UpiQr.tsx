import { qrPath, upiLink, type PayRequest } from '../lib/upi'

/** Drawn in the browser, so the UPI ID is not sent to a QR service. Always dark on white so scanners can read it. */
export default function UpiQr({ request }: { request: PayRequest }) {
  const { size, path } = qrPath(upiLink(request))
  return (
    <svg className="qr" viewBox={`0 0 ${size} ${size}`} shapeRendering="crispEdges" role="img" aria-label="UPI QR code">
      <path d={path} fill="#000" />
    </svg>
  )
}
