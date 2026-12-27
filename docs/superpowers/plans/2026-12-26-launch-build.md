# Launch build plan

> **For agentic workers:** execute task by task with superpowers:executing-plans. Tick each box when its check passes.

**Goal:** Take Fincura from prototype to something that can be launched in India: salary-day month, working household sharing, wall-calendar look, bills, sorted bank imports, UPI collection, password reset and data-protection basics.

**Architecture:** FastAPI + raw SQL in `database/db.py`; one pure helper module for month ranges mirrored in the frontend; one calendar endpoint feeds the new dashboard. No new backend dependency. One small frontend dependency for QR codes.

**Specs:** `../specs/2026-12-26-salary-month-design.md`, `../specs/2026-12-26-household-sharing-design.md`, look: `../specs/wall-calendar-mockup.html`.

## Global constraints
- CLAUDE.md rules: SQL only in `db.py`, `?` placeholders, no f-strings in SQL, `user_id` or verified membership on every query, no ORM, `fetch` only in `api/client.ts`, no CSS modules.
- Every query must run on SQLite and Postgres. Tests run on both (`TEST_DATABASE_URL`).
- Default users (month starts on the 1st, no household) see the same totals as before.

## Review focus
- A payday of 29, 30 or 31 in February: the month starts on the last day, never skips.
- 00:00 to 05:30 in India: "today" is the user's date, not UTC.
- A former member asks for household data: refused, and their entries are personal again.
- The same bank statement imported twice: repeats are flagged and left out by default.
- An account owner deletes their account: other members keep their own entries.

## Tasks
- [ ] 1. **Test harness.** `backend/tests/conftest.py` (in-process client, fresh database per test, SQLite or Postgres); move `test_parser.py` into real tests; delete the script that needs a live server.
- [ ] 2. **Month helper.** `services/months.py`: `month_bounds(month, start_day) -> (first, end_exclusive)`, `month_of(day, start_day)`, `shift_month(month, n)`, `days_in(month, start_day)`. Same cases in `frontend/src/lib/months.ts`.
- [ ] 3. **Salary month everywhere.** `users.month_start_day`; all month filters use ranges; insights, export, budgets, import, recurring SQL moves to `db.py`; `GET /api/charts/calendar`.
- [ ] 4. **Household.** Shared entries, shared budgets, own start day, transfer, remove, new code, revert on leave/delete, currency check.
- [ ] 5. **Bills.** `bills`, `bill_payments`; mark paid creates the expense, undo removes it; shown on the calendar.
- [ ] 6. **Import.** `services/categorizer.py`: clean UPI text, merchant keywords, learn from the person's past entries, duplicate flag; category per row.
- [ ] 7. **Account safety.** Password reset by email, consent record, production refuses the default secret, verification backfill runs once, JSON export fixed.
- [ ] 8. **Look.** Wall, sheet and paper tokens, light and dark; calendar dashboard; quick add; phone bottom bar; every page checked on phone and desktop.
- [ ] 9. **UPI on splits.** QR, pay link, WhatsApp message.
- [ ] 10. **Public pages.** Landing without invented testimonials, privacy, terms.
- [ ] 11. **Check.** Backend tests on both databases, type-check, build, browser run through the main paths, `docs/LAUNCH.md` with integrations and what only the owner can do.
