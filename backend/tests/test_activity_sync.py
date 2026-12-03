import asyncio
import json
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from typing import Any

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import public
from app.core.config import Settings
from app.core.db import Base
from app.models import ActivityLog, IntegrationState
from app.services import github_sync, leetcode_sync, streaks, sync_runner
from app.services.activity_store import SyncError, replace_window


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as db:
        yield db


@pytest.fixture(autouse=True)
def settings(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = Settings(_env_file=None, github_token="t", github_username="ann", leetcode_username="ann-lc")
    for module in (github_sync, leetcode_sync, sync_runner):
        monkeypatch.setattr(module, "get_settings", lambda: fake)


def rows(session: Session, source: str) -> dict[date, int]:
    return {r.date: r.count for r in session.scalars(select(ActivityLog).where(ActivityLog.source == source))}


def test_years_to_fetch_backfills_once_then_refreshes_recent_years() -> None:
    created, today = date(2022, 5, 1), date(2026, 3, 1)
    assert github_sync.years_to_fetch(created, today, full_history=True) == [2022, 2023, 2024, 2025, 2026]
    assert github_sync.years_to_fetch(created, today, full_history=False) == [2025, 2026]
    assert github_sync.years_to_fetch(date(2026, 1, 9), today, full_history=False) == [2026]

def test_replace_window_removes_stale_days_and_keeps_other_sources(session: Session) -> None:
    replace_window(session, "github", "coding", date(2026, 1, 1), date(2026, 1, 31), {date(2026, 1, 5): 2, date(2026, 1, 6): 1})
    replace_window(session, "leetcode", "dsa", date(2026, 1, 1), date(2026, 1, 31), {date(2026, 1, 5): 9})
    replace_window(session, "github", "coding", date(2026, 1, 1), date(2026, 1, 31), {date(2026, 1, 6): 4, date(2026, 2, 1): 3})
    session.commit()
    assert rows(session, "github") == {date(2026, 1, 6): 4}
    assert rows(session, "leetcode") == {date(2026, 1, 5): 9}


def github_payload(days: dict[str, int], created: str = "2025-06-01T00:00:00Z") -> dict[str, Any]:
    return {"data": {"user": {"createdAt": created, "contributionsCollection": {
        "totalCommitContributions": 5, "totalPullRequestContributions": 1, "totalIssueContributions": 0,
        "totalPullRequestReviewContributions": 0, "restrictedContributionsCount": 2,
        "contributionCalendar": {"totalContributions": sum(days.values()),
                                 "weeks": [{"contributionDays": [{"date": d, "contributionCount": c} for d, c in days.items()]}]}}}}}


def test_parse_github_user() -> None:
    created, counts, stats = github_sync.parse_user(github_payload({"2026-01-01": 3, "2026-01-02": 0}))
    assert created == date(2025, 6, 1)
    assert counts == {date(2026, 1, 1): 3}
    assert stats["private_contributions"] == 2 and stats["contributions"] == 3


def test_parse_github_errors_become_sync_errors() -> None:
    with pytest.raises(SyncError, match="Bad credentials"):
        github_sync.parse_user({"errors": [{"message": "Bad credentials"}]})
    with pytest.raises(SyncError, match="not found"):
        github_sync.parse_user({"data": {"user": None}})


def test_parse_leetcode_calendar_uses_utc_days_and_sums() -> None:
    stamp = int(datetime(2026, 3, 4, tzinfo=UTC).timestamp())
    result = leetcode_sync.parse_submission_calendar(json.dumps({str(stamp): 3, str(stamp + 3600): 2}))
    assert result == {date(2026, 3, 4): 5}


def test_parse_leetcode_profile() -> None:
    payload = {"data": {"matchedUser": {"profile": {"ranking": 10}, "userCalendar": {"activeYears": [2025, 2026]},
                                         "submitStats": {"acSubmissionNum": [{"difficulty": "All", "count": 7}, {"difficulty": "Easy", "count": 5},
                                                                             {"difficulty": "Medium", "count": 2}, {"difficulty": "Hard", "count": 0}]}}}}
    years, stats = leetcode_sync.parse_profile(payload)
    assert years == [2025, 2026] and stats["solved"] == 7 and stats["medium"] == 2
    with pytest.raises(SyncError, match="not found"):
        leetcode_sync.parse_profile({"data": {"matchedUser": None}})


def mock(handler: Callable[[httpx.Request], httpx.Response]) -> httpx.MockTransport:
    return httpx.MockTransport(handler)


def test_github_first_sync_backfills_and_stores_stats(session: Session) -> None:
    today = datetime.now(UTC).date()
    calls: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        variables = json.loads(request.content)["variables"]
        calls.append(variables)
        day = variables["to"][:10]
        return httpx.Response(200, json=github_payload({day: 2}, created=f"{today.year - 2}-01-10T00:00:00Z"))

    state = asyncio.run(sync_runner.run_sync(session, "github", transport=mock(handler)))
    assert state.ok is True and state.stats["private_contributions"] == 2
    assert len(calls) >= 2  # latest year plus at least one older window
    assert all((date.fromisoformat(c["to"][:10]) - date.fromisoformat(c["from"][:10])).days <= 365 for c in calls)
    assert sorted(state.stats["years"]) == [str(today.year - 2), str(today.year - 1), str(today.year)]
    assert state.stats["first_year"] == today.year - 2
    assert rows(session, "github")

    # A later sync only refetches recent years and keeps the older year summaries.
    calls.clear()
    state = asyncio.run(sync_runner.run_sync(session, "github", transport=mock(handler)))
    assert state.ok is True and str(today.year - 2) in state.stats["years"]
    assert len(calls) == 3  # rolling window plus this year and last year


def test_failed_sync_keeps_existing_data_and_records_error(session: Session) -> None:
    replace_window(session, "leetcode", "dsa", date(2026, 1, 1), date(2026, 12, 31), {date(2026, 2, 2): 4})
    session.commit()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="down")

    state = asyncio.run(sync_runner.run_sync(session, "leetcode", transport=mock(handler)))
    assert state.ok is False and state.message
    assert rows(session, "leetcode") == {date(2026, 2, 2): 4}
    stored = session.get(IntegrationState, "leetcode")
    assert stored is not None and stored.ok is False and stored.last_success_at is None


def test_github_without_token_reports_clear_error(session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(github_sync, "get_settings", lambda: Settings(_env_file=None, github_token=""))
    state = asyncio.run(sync_runner.run_sync(session, "github"))
    assert state.ok is False and "GITHUB_TOKEN" in (state.message or "")


def test_overlapping_windows_in_one_sync_do_not_duplicate_rows(session: Session) -> None:
    replace_window(session, "github", "coding", date(2025, 12, 1), date(2026, 1, 31), {date(2025, 12, 20): 2})
    replace_window(session, "github", "coding", date(2025, 1, 1), date(2025, 12, 31), {date(2025, 12, 20): 2})
    session.commit()
    assert rows(session, "github") == {date(2025, 12, 20): 2}


def test_heat_levels_are_relative_to_the_busiest_day() -> None:
    assert [streaks.heat_level(count, 8) for count in (0, 1, 2, 3, 4, 6, 8)] == [0, 1, 1, 2, 2, 3, 4]
    assert streaks.heat_level(5, 0) == 0


def test_build_heatmap_marks_future_days_and_ignores_them_for_levels() -> None:
    today = date(2026, 1, 3)
    items = streaks.build_heatmap({date(2026, 1, 2): 2, date(2026, 1, 5): 99}, date(2026, 1, 1), date(2026, 1, 7), today)
    assert len(items) == 7
    assert [item["future"] for item in items] == [False, False, False, True, True, True, True]
    assert items[1]["level"] == 4  # the 99 in the future does not shrink today's levels


def test_activity_endpoint_supports_years_since_first_year(session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(public, "today_india", lambda: date(2026, 6, 15))
    session.add(IntegrationState(source="github", username="ann", last_success_at=datetime.now(UTC), ok=True, stats={
        "contributions": 9, "first_year": 2024, "years": {"2025": {"contributions": 4, "commits": 3}},
    }))
    replace_window(session, "github", "coding", date(2024, 1, 1), date(2026, 12, 31),
                   {date(2025, 3, 1): 3, date(2025, 3, 2): 1, date(2026, 6, 14): 2})
    session.commit()

    rolling = public.get_activity("github", None, session)
    assert rolling.years == [2026, 2025, 2024] and rolling.year is None
    assert len(rolling.items) == 365 and rolling.total_count == 2 and rolling.current_streak == 1

    year = public.get_activity("github", 2025, session)
    assert year.start == date(2025, 1, 1) and year.end == date(2025, 12, 31) and len(year.items) == 365
    assert year.total_count == 4 and year.longest_streak == 2 and year.stats["commits"] == 3
    assert "years" not in year.stats

    current = public.get_activity("github", 2026, session)
    assert any(item.future for item in current.items) and current.total_count == 2

    with pytest.raises(HTTPException):
        public.get_activity("github", 2023, session)
