from datetime import date

from app.services.streaks import calculate_streaks


def test_empty_history() -> None:
    assert calculate_streaks(set(), date(2026, 10, 27)) == (0, 0, 0)


def test_only_today() -> None:
    assert calculate_streaks({date(2026, 10, 27)}, date(2026, 10, 27)) == (1, 1, 1)


def test_only_yesterday_keeps_current_streak_alive() -> None:
    assert calculate_streaks({date(2026, 10, 26)}, date(2026, 10, 27)) == (1, 1, 1)


def test_gap_of_one_day_breaks_streak() -> None:
    assert calculate_streaks({date(2026, 10, 24), date(2026, 10, 26)}, date(2026, 10, 27)) == (1, 1, 2)


def test_longest_of_two_separate_runs() -> None:
    active = {date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 3), date(2026, 10, 10), date(2026, 10, 11)}
    assert calculate_streaks(active, date(2026, 10, 11)) == (2, 3, 5)


def test_streak_runs_cross_month_and_year_boundaries() -> None:
    active = {date(2025, 12, 30), date(2025, 12, 31), date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)}
    assert calculate_streaks(active, date(2026, 1, 3)) == (5, 5, 5)


def test_future_dates_are_ignored() -> None:
    active = {date(2026, 10, 26), date(2026, 10, 27), date(2026, 10, 28)}
    assert calculate_streaks(active, date(2026, 10, 27)) == (2, 2, 2)
