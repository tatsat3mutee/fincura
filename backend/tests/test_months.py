from datetime import date, timedelta

import pytest

from services.months import month_bounds, month_days, month_of, shift_month

# The frontend checks the same list: frontend/src/lib/months.check.ts
CASES = [
    ("2026-10", 1, "2026-10-01", "2026-11-01"),
    ("2026-10", 10, "2026-10-10", "2026-11-10"),
    ("2026-12", 10, "2026-12-10", "2027-01-10"),   # over New Year
    ("2026-01", 30, "2026-01-30", "2026-02-28"),   # February is short
    ("2026-02", 30, "2026-02-28", "2026-03-30"),
    ("2028-02", 30, "2028-02-29", "2028-03-30"),   # leap year
    ("2026-02", 29, "2026-02-28", "2026-03-29"),
    ("2028-02", 29, "2028-02-29", "2028-03-29"),
    ("2026-04", 31, "2026-04-30", "2026-05-31"),
    ("2026-02", 31, "2026-02-28", "2026-03-31"),
]


@pytest.mark.parametrize("month,start_day,first,after", CASES)
def test_bounds(month, start_day, first, after):
    assert month_bounds(month, start_day) == (first, after)
    assert month_of(date.fromisoformat(first), start_day) == month
    assert month_of(date.fromisoformat(after) - timedelta(days=1), start_day) == month
    assert month_of(date.fromisoformat(after), start_day) == shift_month(month, 1)


def test_long_budget_spans_salary_months():
    assert month_bounds("2026-11", 31, 3) == ("2026-11-30", "2027-02-28")


@pytest.mark.parametrize("start_day", range(1, 32))
def test_every_day_belongs_to_exactly_one_month(start_day):
    day, seen = date(2027, 12, 1), []
    month = month_of(day, start_day)
    while day < date(2029, 2, 1):
        assert day in month_days(month_of(day, start_day), start_day)
        if month_of(day, start_day) != month:
            month = month_of(day, start_day)
            seen.append(month)
        day += timedelta(days=1)
    assert seen == [shift_month(seen[0], i) for i in range(len(seen))]


def test_shift_month():
    assert shift_month("2026-12", 1) == "2027-01"
    assert shift_month("2026-01", -1) == "2025-12"
    assert shift_month("2026-05", -17) == "2024-12"
