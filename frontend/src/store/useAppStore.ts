import { create } from 'zustand'
import type { Household, Scope } from '../types'

export interface Toast {
  id: string
  type: 'success' | 'error'
  message: string
  undo?: () => void
}

interface AppStore {
  /** YYYY-MM, or null for "whatever month it is now" so the app rolls over by itself. */
  month: string | null
  setMonth: (month: string | null) => void
  scope: Scope
  setScope: (scope: Scope) => void
  household: Household | null
  setHousehold: (h: Household | null) => void
  toasts: Toast[]
  addToast: (type: Toast['type'], message: string, undo?: () => void) => void
  removeToast: (id: string) => void
  /** Goes up after every change to entries, bills or budgets; pages fetch again when it does. */
  version: number
  changed: () => void
  /** The add/edit entry dialog can be opened from any page. */
  adding: boolean
  setAdding: (v: boolean) => void
}

export const useAppStore = create<AppStore>()((set) => ({
  month: null,
  setMonth: (month) => set({ month }),
  scope: 'mine',
  setScope: (scope) => set({ scope, month: null }),
  household: null,
  setHousehold: (household) => set((s) => ({ household, scope: household ? s.scope : 'mine' })),
  toasts: [],
  addToast: (type, message, undo) =>
    set(() => ({ toasts: [{ id: crypto.randomUUID?.() ?? String(Math.random()), type, message, undo }] })), // only the newest, so they never cover the page
  removeToast: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
  version: 0,
  changed: () => set((s) => ({ version: s.version + 1 })),
  adding: false,
  setAdding: (adding) => set({ adding }),
}))
