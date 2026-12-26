# Salary-day month

Status: behaviour approved 26 Dec 2026. Look awaiting approval (see "Look"). Build this before household sharing.

## Why
People are paid on the 5th, 10th or last day, but every Fincura total starts on the 1st. That mixes two salaries in one month, so "left" is wrong.

## Goals
- A person picks the day their month starts (1 to 31). Default 1, so existing users see no change.
- Every total follows it: dashboard, transactions, income plan, budgets, charts, insights, PDF statement.
- Changing the day only regroups entries. Entry dates never change.

## Not in this version
Recurring bills, summary emails, goal pacing, several salaries with different days.

## Anti-goals
Two screens showing different numbers for the same month. A month whose dates are not visible.

## Rules
- A month is named after the calendar month it starts in: start day 10, "October" = 10 Oct to 9 Nov.
- If the month is shorter than the start day, it starts on that month's last day (30 → 28 or 29 Feb, back to 30 in March).
- A month ends the day before the next one starts.
- A 2, 3, 6 or 12 month budget runs from its first month's start to the start of the month after its last.
- "₹/day left" = left to spend ÷ days remaining in the salary month, today included.
- Charts by day are ordered from the start day, not from 1.

## Approaches
1. **Date ranges in one helper (picked).** Turn (month, start day) into start and end dates once; every query filters `txn_date >= ? AND txn_date < ?`. Works on SQLite and Postgres and uses the existing date index.
2. Store a month label on every entry. Faster to group, but changing the day means rewriting every entry.
3. Calculate the month inside each SQL query. No helper, but the short-month rule is repeated everywhere and differs between SQLite and Postgres.

## Builder notes
- `users.month_start_day INTEGER NOT NULL DEFAULT 1`, validated 1 to 31, added through `_SCHEMA_MIGRATIONS`; read and saved through the profile endpoints.
- One backend helper gives a month's bounds and the month containing a date. One frontend helper mirrors it so the Profile preview is instant. Test both against the same cases.
- Replace every `substr(txn_date,1,7)` and `strftime('%Y-%m', …)` month filter. `strftime` does not exist in Postgres, so spending alerts, goal projections and the month forecast probably fail in production today (read from code, not tested live). This change removes it.
- Move the SQL in `insights.py`, `budgets.py` and `export.py` that this touches into `database/db.py`, per CLAUDE.md.
- "Today" must be the user's date. The frontend uses UTC now, which is yesterday in India until 05:30; use the local date and send it with insight requests.
- Planned income stays keyed by month name.

## Tests
Start days 1, 10, 29, 30, 31; February in normal and leap years; year end; first and last day of a month; budgets across several months; default user unchanged.
`test_api.py` needs a running server, so `pytest` stops at collection when none is running. New tests run in-process.

## Look
Reference: `wall-calendar-mockup.html` in this folder (throwaway, not product code).

The dashboard becomes a printed Indian wall calendar on a deep green wall.
- The sheet starts on payday, marked marigold. Weekday columns stay fixed and Sundays are red.
- Each day fills with ink by how much was spent. Today is circled by hand in red.
- Days still to come show the daily amount left, in pencil.
- Tapping a day shows its entries beside the sheet, or below it on a phone.
- Existing fonts and brand green are kept. Marigold and two ink colours are new tokens.
- Every day is a real button with a spoken label; amounts are text, never colour alone; motion respects reduced-motion.
