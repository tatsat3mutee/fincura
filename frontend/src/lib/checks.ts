// Run with: npm test. The month cases match backend/tests/test_months.py.
import { monthDays, monthOf, addDays, shiftMonth } from './months'
import { parseQuick } from './quickAdd'
import { readPayPage, upiLink } from './upi'

let failed = 0
function same(name: string, got: unknown, want: unknown) {
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    failed++
    console.error(`FAIL ${name}\n  got  ${JSON.stringify(got)}\n  want ${JSON.stringify(want)}`)
  }
}

const MONTHS: [string, number, string, string][] = [
  ['2026-10', 1, '2026-10-01', '2026-10-31'], ['2026-10', 10, '2026-10-10', '2026-11-09'],
  ['2026-12', 10, '2026-12-10', '2027-01-09'], ['2026-01', 30, '2026-01-30', '2026-02-27'],
  ['2026-02', 30, '2026-02-28', '2026-03-29'], ['2028-02', 30, '2028-02-29', '2028-03-29'],
  ['2026-04', 31, '2026-04-30', '2026-05-30'], ['2026-02', 31, '2026-02-28', '2026-03-30'],
]
for (const [month, start, first, last] of MONTHS) {
  const days = monthDays(month, start)
  same(`${month} from ${start}`, [days[0], days[days.length - 1]], [first, last])
  same(`${first} is in ${month}`, monthOf(first, start), month)
  same(`day after ${last}`, monthOf(addDays(last, 1), start), shiftMonth(month, 1))
}

const quick = (t: string) => {
  const e = parseQuick(t, '2026-12-20', '2026-12-26')
  return e && [e.amount, e.note, e.day, e.type]
}
same('plain', quick('auto 120'), [120, 'auto', '2026-12-20', 'expense'])
same('amount first', quick('120 auto'), [120, 'auto', '2026-12-20', 'expense'])
same('quantity', quick('2 chai 40'), [40, '2 chai', '2026-12-20', 'expense'])
same('kal', quick('chai 20 kal'), [20, 'chai', '2026-12-25', 'expense'])
same('parso', quick('parso petrol 500'), [500, 'petrol', '2026-12-24', 'expense'])
same('commas and rupee sign', quick('₹1,250.50 bigbasket'), [1250.5, 'bigbasket', '2026-12-20', 'expense'])
same('rs glued', quick('milk 60rs'), [60, 'milk', '2026-12-20', 'expense'])
same('k', quick('rent 18k'), [18000, 'rent', '2026-12-20', 'expense'])
same('lakh', quick('car 1.5 lakh'), [150000, 'car', '2026-12-20', 'expense'])
same('income by plus', quick('+500 raj returned'), [500, 'raj returned', '2026-12-20', 'income'])
same('income by word', quick('salary 52000'), [52000, 'salary', '2026-12-20', 'income'])
same('no amount yet', quick('auto'), null)
same('digits inside a word', quick('a4 paper'), null)
same('digits inside a word, with amount', quick('a4 paper 90'), [90, 'a4 paper', '2026-12-20', 'expense'])
same('only an amount', quick('250'), [250, '', '2026-12-20', 'expense'])
same('kalakand is not kal', quick('kalakand 90'), [90, 'kalakand', '2026-12-20', 'expense'])

same('upi link', upiLink({ upi: 'a.b@ybl', name: 'A & B', amount: 450, note: 'Dinner' }),
  'upi://pay?pa=a.b%40ybl&pn=A%20%26%20B&am=450.00&cu=INR&tn=Dinner')
same('pay page', readPayPage('#upi=ab%40ybl&name=A&amount=45.5&note=x'), { upi: 'ab@ybl', amount: 45.5, name: 'A', note: 'x' })
same('pay page, bad id', readPayPage('#upi=javascript:1&amount=4'), null)
same('pay page, bad amount', readPayPage('#upi=ab%40ybl&amount=-4'), null)

if (failed) throw new Error(`${failed} checks failed`)
console.log('All checks passed')
