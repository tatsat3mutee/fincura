import { useState } from 'react'
import { api } from '../api/client'
import { useCategories, useSave } from '../lib/hooks'
import type { Category } from '../types'

interface Props { kind: 'expense' | 'income'; value: number | null; onChange: (id: number) => void }

export default function CategoryPicker({ kind, value, onChange }: Props) {
  const { categories, reload } = useCategories(kind)
  const [name, setName] = useState<string | null>(null)
  const { busy, error, save } = useSave()

  const add = () => save(async () => {
    const made = await api.post<Category>('/categories', { name, icon: '🏷️', type: kind })
    reload()
    onChange(made.id)
    setName(null)
  })

  return (
    <div className="field" role="group" aria-label="Category">
      <span>Category</span>
      <div className="chips">
        {categories.map(c => (
          <button key={c.id} type="button" className="chip" aria-pressed={c.id === value} onClick={() => onChange(c.id)}>
            {c.icon} {c.name}
          </button>
        ))}
        {name === null && <button type="button" className="chip" onClick={() => setName('')}>+ New</button>}
      </div>
      {name !== null && (
        <div className="row">
          <input className="input" style={{ flex: '1 1 160px', width: 'auto' }} value={name} maxLength={30} autoFocus aria-label="New category name"
            onChange={e => setName(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); if (name.trim()) add() } }} />
          <button type="button" className="btn btn--line" disabled={busy || !name.trim()} onClick={add}>Add category</button>
        </div>
      )}
      <p className="error" role="alert">{error}</p>
    </div>
  )
}
