import { api } from '../api/client'
import type { BillDue } from '../types'
import { useAppStore } from '../store/useAppStore'
import { messageOf } from './hooks'
import { todayISO } from './months'

export async function undoBill(b: BillDue) {
  const { addToast, changed } = useAppStore.getState()
  try {
    await api.del(`/bills/${b.bill_id}/pay?due_date=${b.due_date}`)
    changed()
  } catch (e) { addToast('error', messageOf(e)) }
}

export async function payBill(b: BillDue, amount = b.amount) {
  const { addToast, changed } = useAppStore.getState()
  try {
    const { matched_existing } = await api.post<{ matched_existing: boolean }>(`/bills/${b.bill_id}/pay`, {
      due_date: b.due_date, paid_on: todayISO(), amount,
    })
    changed()
    addToast('success', matched_existing ? `${b.name} matched to an expense you already had` : `${b.name} paid and added to your expenses`, () => undoBill(b))
  } catch (e) { addToast('error', messageOf(e)) }
}
