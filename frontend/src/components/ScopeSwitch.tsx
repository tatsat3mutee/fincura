import type { Household, Scope } from '../types'

interface Props { household: Household | null; scope: Scope; onChange: (s: Scope) => void }

/** Only people in a household see it. */
export default function ScopeSwitch({ household, scope, onChange }: Props) {
  if (!household) return null
  return (
    <div className="seg" role="group" aria-label="Whose money">
      <button aria-pressed={scope === 'mine'} onClick={() => onChange('mine')}>Mine</button>
      <button aria-pressed={scope === 'home'} onClick={() => onChange('home')}>Home</button>
    </div>
  )
}
