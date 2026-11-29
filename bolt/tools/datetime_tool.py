"""Date and time tool — today, now, weekday, days-until helpers."""

from __future__ import annotations

from datetime import date, datetime


def now_string(now: datetime | None = None) -> str:
    """Return the current date and time in a friendly format."""
    current = now or datetime.now()
    return current.strftime("%A %d %B %Y, %H:%M")


def today_string(today: date | None = None) -> str:
    """Return today's date in a friendly format."""
    day = today or date.today()
    return day.strftime("%A %d %B %Y")


def weekday_of(year: int, month: int, day: int) -> str:
    """Return the weekday name for a given date (raises ValueError if invalid)."""
    return date(year, month, day).strftime("%A")


def days_until(year: int, month: int, day: int, today: date | None = None) -> int:
    """Return whole days from *today* until the given date (may be negative)."""
    anchor = today or date.today()
    return (date(year, month, day) - anchor).days
