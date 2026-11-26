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


def build_heatmap(counts: dict[date, int], today: date) -> list[dict[str, date | int]]:
    start = today - timedelta(days=364)
    return [{"date": day, "count": count, "level": 0 if count == 0 else 1 if count == 1 else 2 if count <= 3 else 3 if count <= 6 else 4}
            for offset in range(365)
            for day in [start + timedelta(days=offset)]
            for count in [sum(value for entry_date, value in counts.items() if entry_date == day)]]
