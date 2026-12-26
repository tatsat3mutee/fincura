import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useAppStore } from '../store/useAppStore'
import type { Category } from '../types'
import { monthOf, todayISO } from './months'

/** Fetch on mount and whenever the path changes or something was saved. Pass null to wait. */
export function useLoad<T>(path: string | null) {
  const version = useAppStore((s) => s.version)
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const latest = useRef(0)
  const load = useCallback(() => {
    const call = ++latest.current
    if (!path) { setData(null); return }
    api.get<T>(path)
      .then(d => { if (call === latest.current) { setData(d); setError('') } })
      .catch(e => { if (call === latest.current) setError(messageOf(e)) })
  }, [path])
  useEffect(load, [load, version])
  return { data, error, reload: load }
}

export const messageOf = (e: unknown) => (e instanceof Error ? e.message : 'Something went wrong. Try again.')

/** Whose money and which salary month the person is looking at. */
export function useMonth() {
  const { user } = useAuth()
  const { month, setMonth, scope, household } = useAppStore()
  const startDay = (scope === 'home' ? household?.month_start_day : user?.month_start_day) ?? 1
  const today = todayISO()
  const thisMonth = monthOf(today, startDay)
  return { scope, startDay, today, thisMonth, month: month ?? thisMonth, setMonth, currency: user?.currency ?? 'INR' }
}

let cached: Promise<Category[]> | null = null
export const forgetCategories = () => { cached = null }

export function useCategories(kind?: 'expense' | 'income') {
  const [all, setAll] = useState<Category[]>([])
  const load = useCallback(() => {
    cached ??= api.get<Category[]>('/categories')
    cached.then(setAll).catch(() => { cached = null })
  }, [])
  useEffect(load, [load])
  const reload = () => { cached = null; load() }
  return { categories: kind ? all.filter(c => c.type === kind || c.type === 'both') : all, reload }
}

/** Run a save, showing its error. Returns true when it worked. */
export function useSave() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function save(work: () => Promise<unknown>): Promise<boolean> {
    setBusy(true)
    setError('')
    try {
      await work()
      return true
    } catch (e) {
      setError(messageOf(e))
      return false
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, setError, save }
}
