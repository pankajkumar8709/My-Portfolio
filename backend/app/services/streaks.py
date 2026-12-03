from datetime import date, timedelta
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")


def calculate_streaks(active_dates: set[date], today: date) -> tuple[int, int, int]:
    dates = {day for day in active_dates if day <= today}
    if not dates:
        return 0, 0, 0
    anchor = today if today in dates else today - timedelta(days=1)
    current = 0
    while anchor in dates:
        current += 1
        anchor -= timedelta(days=1)
    longest = run = 0
    previous: date | None = None
    for day in sorted(dates):
        run = run + 1 if previous is not None and day == previous + timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day
    return current, longest, len(dates)


def heat_level(count: int, peak: int) -> int:
    """0 for no activity, otherwise 1-4 by quarter of the busiest day in the range (like GitHub)."""
    if count <= 0 or peak <= 0:
        return 0
    return min(4, max(1, -(-count * 4 // peak)))


def build_heatmap(counts: dict[date, int], start: date, end: date, today: date) -> list[dict[str, date | int | bool]]:
    """One entry per day from start to end. Days after today are flagged so the grid keeps a full-year shape."""
    days = [start + timedelta(days=offset) for offset in range((end - start).days + 1)]
    peak = max((counts.get(day, 0) for day in days if day <= today), default=0)
    return [
        {"date": day, "count": counts.get(day, 0), "level": heat_level(counts.get(day, 0), peak), "future": day > today}
        for day in days
    ]