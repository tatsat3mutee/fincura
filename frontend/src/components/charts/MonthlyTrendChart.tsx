import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { MonthlyTrendData } from '../../types'
import { money } from '../../types'
import { brief } from '../Calendar'

/** Income next to spending for each month. */
export default function MonthlyTrendChart({ data, currency }: { data: MonthlyTrendData; currency: string }) {
  const rows = data.labels.map((month, i) => ({ month, Income: data.income[i], Spent: data.expense[i] }))
  const tick = { fontSize: 13, fill: 'var(--pencil)' }
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={rows} barGap={2} margin={{ left: -8, right: 0, top: 8 }}>
        <CartesianGrid vertical={false} stroke="var(--rule)" />
        <XAxis dataKey="month" tick={tick} axisLine={false} tickLine={false} />
        <YAxis tick={tick} axisLine={false} tickLine={false} tickFormatter={brief} width={52} />
        <Tooltip formatter={(v: number) => money(v, currency)} cursor={{ fill: 'var(--tint)' }}
          contentStyle={{ background: 'var(--paper)', border: '1px solid var(--rule)', borderRadius: 10, color: 'var(--ink)' }} />
        <Legend formatter={v => <span style={{ color: 'var(--ink)' }}>{v}</span>} />
        <Bar dataKey="Income" fill="var(--income)" radius={[5, 5, 0, 0]} isAnimationActive={false} />
        <Bar dataKey="Spent" fill="var(--spend)" radius={[5, 5, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  )
}
