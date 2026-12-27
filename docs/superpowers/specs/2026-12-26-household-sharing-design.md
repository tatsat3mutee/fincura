# Household sharing

Status: behaviour approved 26 Dec 2026. Look awaiting approval (see "Look"). Build after the salary-day month.

## Why
Couples and families are who we expect to pay. Today people can join a household but nobody can see anything shared.

## Goals
- Mark any entry Personal or Shared. Personal is the default, for income too.
- Members see shared spending, who paid what, and shared budgets.
- The household has its own month start day, because partners may be paid on different days.

## Not in this version
Settling up or who owes whom, shared goals, belonging to several households, paid plans.

## Anti-goals
Exposing a personal entry in any way, including its count, total or category.

## Rules
- Sharing needs a household. Without one, the switch leads to creating or joining one.
- The server attaches the household from the person's membership. It never accepts a household id from the browser.
- Everyone in the household sees shared entries. Only the person who added one can edit, delete or unshare it.
- A shared entry still counts in the full amount in its owner's own totals.
- Any member can add or change a shared budget. It counts shared spending by everyone.
- Joining shares nothing by itself. Entries added before joining can be marked Shared one by one.
- When someone leaves, their entries become personal again and disappear from the household. Same for everyone if the household is deleted.

## Approaches
1. **Use the existing `visibility` and `household_id` on each entry (picked).** The columns and index already exist; they need writing, reading and permission checks.
2. A separate shared ledger with copies. Strong separation, but edits must be kept in step.
3. Share everything, hide exceptions. Fuller picture, but one missed exception exposes something private.

## My calls, please check
- The owner chooses the household's start day; it begins as the owner's own.
- An owner can hand ownership to another member, then leave. Today an owner with members is told to transfer, but no such option exists.
- An owner can remove a member and replace the invite code, so an old code stops working.
- Members must use the same currency, because adding rupees to dollars would give a wrong total.
- Shared income is listed but never mixed into "shared spending".

## Builder notes
- `households.month_start_day INTEGER NOT NULL DEFAULT 1`.
- Every household query verifies membership, then filters `household_id = ? AND visibility = 'shared'`.
- Household budgets use `household_id` with `user_id` empty; the table and its unique rule already allow this.
- `leave_household` reads a count by position, which does not work with the Postgres wrapper's dictionary rows. Name the column.
- Bank import keeps saving entries as Personal.

## Tests
A non-member, a former member and a member each request household data; personal entries never appear in lists, totals or budgets; a member cannot edit another's entry; leaving, removal and deletion return entries to personal; mixed currency is refused.

## Look
Reference: `wall-calendar-mockup.html` in this folder (throwaway, not product code).

Same calendar as the salary month, with a Mine / Home switch. In Home, each person has their own ink: a day's fill is split by who paid, and names carry the same ink with the amount beside them. Entries show who added them. A line says personal entries never appear here.
