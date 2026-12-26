import { api } from '../api/client'
import EntryForm from '../components/EntryForm'
import { messageOf } from '../lib/hooks'
import { useAppStore } from '../store/useAppStore'
import type { Transaction } from '../types'

/** The entry dialog plus its saving, used by every page that can add or change an entry. */
export default function EntryEditor({ entry, day, onClose }: { entry?: Transaction; day?: string; onClose: () => void }) {
  const { household, scope, addToast, changed } = useAppStore()

  async function remove(t: Transaction) {
    try {
      await api.del(`/transactions/${t.id}`)
      onClose()
      changed()
      addToast('success', 'Entry deleted', () => {
        const { type, amount, category_id, note, txn_date, visibility } = t
        api.post('/transactions', { type, amount, category_id, note, txn_date, visibility })
          .then(changed).catch(e => addToast('error', messageOf(e)))
      })
    } catch (e) {
      addToast('error', messageOf(e))
    }
  }

  return (
    <EntryForm entry={entry} day={day} household={household} shareFirst={scope === 'home'} onClose={onClose}
      onSaved={message => { onClose(); changed(); addToast('success', message) }}
      onDelete={entry && (() => remove(entry))} />
  )
}
