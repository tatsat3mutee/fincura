import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { useAppStore, type Toast } from '../store/useAppStore'

export function ToastContainer() {
  const toasts = useAppStore((s) => s.toasts)
  return createPortal(
    <div className="toast-container" role="status">{toasts.map(t => <Item key={t.id} toast={t} />)}</div>,
    document.body,
  )
}

function Item({ toast }: { toast: Toast }) {
  const remove = useAppStore((s) => s.removeToast)
  useEffect(() => {
    const timer = setTimeout(() => remove(toast.id), toast.undo ? 8000 : 4500)
    return () => clearTimeout(timer)
  }, [toast, remove])
  return (
    <div className={`toast toast--${toast.type}`}>
      <span>{toast.message}</span>
      <button onClick={() => { toast.undo?.(); remove(toast.id) }}>{toast.undo ? 'Undo' : 'Close'}</button>
    </div>
  )
}
