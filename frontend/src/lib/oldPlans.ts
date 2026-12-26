import { api } from '../api/client'

/** The first version kept planned income in this browser only. Move it to the account, once. */
export async function moveOldPlans(userId: number): Promise<boolean> {
  const prefix = `fincura_income_${userId}_`
  const keys = Object.keys(localStorage).filter(k => k.startsWith(prefix) && /^\d{4}-\d{2}$/.test(k.slice(prefix.length))).sort()
  let moved = false
  for (const key of keys) {
    const amount = Number(localStorage.getItem(key))
    if (amount > 0) {
      const ok = await api.put('/profile/planned-income', { month: key.slice(prefix.length), amount }).then(() => true, () => false)
      if (!ok) continue
      moved = true
    }
    localStorage.removeItem(key)
  }
  return moved
}
