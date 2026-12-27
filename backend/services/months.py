"""Salary months.

A month is named after the calendar month it starts in. With a start day of 10,
"2026-10" runs from 10 October to 9 November. When a calendar month is shorter
than the start day, the salary month starts on that month's last day.

frontend/src/lib/months.ts mirrors these rules; keep both in step.
"""
import calendar
from datetime import date, timedelta


def _split(month: str) -> tuple[int, int]:
    year, mo = month.split("-")
    return int(year), int(mo)


def shift_month(month: str, n: int) -> str:
    year, mo = _split(month)
    total = year * 12 + (mo - 1) + n
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def first_day(month: str, start_day: int = 1) -> date:
    year, mo = _split(month)
    return date(year, mo, min(start_day, calendar.monthrange(year, mo)[1]))


def month_bounds(month: str, start_day: int = 1, months: int = 1) -> tuple[str, str]:
    """First day and the day after the last, as ISO dates. Spans `months` salary months."""
    return (
        first_day(month, start_day).isoformat(),
        first_day(shift_month(month, months), start_day).isoformat(),
    )


def month_of(day: date, start_day: int = 1) -> str:
    """The salary month a date belongs to."""
    month = f"{day.year:04d}-{day.month:02d}"
    return month if day >= first_day(month, start_day) else shift_month(month, -1)


def month_days(month: str, start_day: int = 1) -> list[date]:
    start = first_day(month, start_day)
    end = first_day(shift_month(month, 1), start_day)
    return [start + timedelta(days=i) for i in range((end - start).days)]
