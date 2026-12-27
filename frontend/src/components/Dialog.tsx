import { useEffect, useId, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

interface Props { title: string; onClose?: () => void; children: ReactNode }

/** Closes on Escape or the X, not on a stray tap outside, which would lose typed text. */
export default function Dialog({ title, onClose, children }: Props) {
  const id = useId()
  const box = useRef<HTMLDivElement>(null)
  // Read while rendering: autoFocus moves the focus before the effect runs
  const before = useRef(document.activeElement as HTMLElement | null).current
  const close = useRef(onClose)
  close.current = onClose

  useEffect(() => {
    const el = box.current!
    if (!el.contains(document.activeElement)) {
      (el.querySelector<HTMLElement>('[data-first]') ?? el).focus()
    }
    const root = document.getElementById('root')!
    root.inert = true
    document.body.style.overflow = 'hidden'
    return () => {
      root.inert = false
      document.body.style.overflow = ''
      before?.focus?.()
    }
  }, [before])

  return createPortal(
    <div className="veil" onKeyDown={e => { if (e.key === 'Escape') close.current?.() }}>
      <div className="dialog" role="dialog" aria-modal="true" aria-labelledby={id} ref={box} tabIndex={-1}>
        <div className="dialog-head">
          <h2 id={id}>{title}</h2>
          {onClose && <button type="button" className="round" onClick={onClose} aria-label="Close">×</button>}
        </div>
        {children}
      </div>
    </div>,
    document.body,
  )
}
