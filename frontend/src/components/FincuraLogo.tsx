/** The rupee on a calendar page. public/icons holds the same drawing. */
export default function FincuraLogo({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" style={{ flexShrink: 0 }} aria-hidden="true">
      <defs><linearGradient id="fincura-mark" x2="0" y2="1"><stop stopColor="#5b96ff" /><stop offset="1" stopColor="#1f5ce6" /></linearGradient></defs>
      <rect width="64" height="64" rx="16" fill="url(#fincura-mark)" />
      <rect x="2.5" y="2.5" width="59" height="59" rx="13.5" fill="none" stroke="#fff" strokeOpacity=".25" strokeWidth="2" />
      <path d="M21 17h22M21 26.5h22M21 17h7c13 0 13 18.5 0 18.5h-7L37 50" fill="none" stroke="#fff" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
