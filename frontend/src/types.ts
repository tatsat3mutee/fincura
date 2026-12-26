export interface User {
  id: number
  name: string
  email: string
  currency: string
  created_at: string
  email_verified: boolean
  month_start_day: number
  upi_id: string | null
  has_password: boolean
  needs_consent: boolean
}

export type Scope = 'mine' | 'home'

export interface Transaction {
  id: number
  user_id: number
  category_id: number
  type: 'expense' | 'income'
  amount: number
  note: string | null
  txn_date: string
  visibility: 'personal' | 'shared'
  created_at: string
  updated_at: string
  category_name: string
  category_icon: string
  category_color: string
  added_by: string
}

export interface Category {
  id: number
  name: string
  icon: string
  color: string
  type: 'expense' | 'income' | 'both'
}

export interface MonthlyTrendData {
  labels: string[]
  income: number[]
  expense: number[]
}

export interface CategoryBreakdown {
  labels: string[]
  amounts: number[]
  colors: string[]
  icons: string[]
}

export interface Budget {
  id: number
  category_id: number
  month: string
  limit_amount: number
  period_months: number
  spent: number
  category_name: string
  category_icon: string
  category_color: string
}

export interface Goal {
  id: number
  name: string
  target_amount: number
  saved_amount: number
  target_date: string | null
  icon: string
  color: string
  status: 'active' | 'completed' | 'paused'
  scheme_type: string | null
  institution: string | null
  scheme_notes: string | null
  created_at: string
  updated_at: string
}

export interface HouseholdMember {
  id: number
  name: string
  email: string
  role: 'owner' | 'member'
  joined_at: string
}

export interface Household {
  id: number
  name: string
  invite_code: string
  created_by: number
  created_at: string
  role: 'owner' | 'member'
  month_start_day: number
  members: HouseholdMember[]
}

export interface UserStats {
  total_txns: number
  total_spent: number
  total_earned: number
}

export function formatCurrency(amount: number, currency = 'INR'): string {
  return new Intl.NumberFormat(currency === 'INR' ? 'en-IN' : undefined, {
    style: 'currency',
    currency,
    minimumFractionDigits: Number.isInteger(amount) ? 0 : 2,
    maximumFractionDigits: 2,
  }).format(amount)
}

export interface SplitMember {
  id: number
  name: string
  share_amount: number
  paid: boolean
}

export interface Split {
  id: number
  title: string
  total_amount: number
  created_at: string
  members: SplitMember[]
}

export interface BillDue {
  bill_id: number
  name: string
  due_date: string
  amount: number
  category_name: string
  category_icon: string
  paid: boolean
  paid_on: string | null
  overdue: boolean
}

export interface Bill {
  id: number
  name: string
  amount: number
  category_id: number
  every_months: 1 | 2 | 3 | 6 | 12
  first_due: string
  last_due: string | null
  visibility: 'personal' | 'shared'
  category_name: string
  category_icon: string
  category_color: string
}

export interface CalendarDay { date: string; spent: number; income: number; by: Record<string, number> }

/** One salary month as the server worked it out. Every screen that shows "left" uses this. */
export interface MonthSheet {
  scope: Scope
  month: string
  this_month: string
  start_day: number
  start: string
  end: string
  today: string
  days: CalendarDay[]
  income: number
  planned_income: number | null
  spent: number
  limit: number | null
  left: number | null
  bills_due: number
  days_left: number
  per_day: number | null
  bills: BillDue[]
  people: { id: number; name: string; spent: number }[]
  household_name: string | null
}

export interface ImportRow {
  txn_date: string
  type: 'expense' | 'income'
  amount: number
  note: string
  category_id: number
  category_from: 'you' | 'name' | 'none'
  repeat: boolean
}

/** Whole rupees, for places where paise only add noise. */
export function money(amount: number, currency = 'INR'): string {
  return new Intl.NumberFormat(currency === 'INR' ? 'en-IN' : undefined, {
    style: 'currency', currency, maximumFractionDigits: 0,
  }).format(Math.round(amount))
}
