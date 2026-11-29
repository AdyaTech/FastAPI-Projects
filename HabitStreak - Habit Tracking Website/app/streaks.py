"""Streak and completion maths. Pure functions, so they are easy to test."""
from datetime import date, timedelta

DAY = timedelta(days=1)


def streaks(days: set[date], today: date) -> tuple[int, int]:
    """Return (current, longest) streak in days.

    The current streak survives until the end of today: if you have not checked in yet today,
    it is counted up to yesterday instead of showing 0.
    """
    d = today if today in days else today - DAY
    current = 0
    while d in days:
        current += 1
        d -= DAY
    longest = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == DAY else 1
        longest = max(longest, run)
        prev = d
    return current, longest


def completion_rate(days: set[date], today: date, since: date, window: int = 30) -> int:
    """Percent of the last `window` days (or fewer, if the habit is newer) that were completed."""
    span = min(window, (today - since).days + 1)
    if span <= 0:
        return 0
    start = today - timedelta(days=span - 1)
    done = sum(1 for d in days if start <= d <= today)
    return round(100 * done / span)


def history_window(today: date, weeks: int = 12) -> list[date]:
    """Dates from the Monday `weeks-1` weeks ago up to today, so a 7-row grid lines up by week."""
    monday = today - timedelta(days=today.weekday())
    start = monday - timedelta(weeks=weeks - 1)
    return [start + timedelta(days=i) for i in range((today - start).days + 1)]
