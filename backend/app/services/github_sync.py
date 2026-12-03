from datetime import UTC, date, datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.activity_store import SyncError, replace_window

GRAPHQL_URL = "https://api.github.com/graphql"
ROLLING_DAYS = 365
QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    createdAt
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def years_to_fetch(created: date, today: date, *, full_history: bool) -> list[int]:
    """Calendar years to refresh: every year since sign-up on the first run, otherwise this year and last year."""
    first = created.year if full_history else max(created.year, today.year - 1)
    return list(range(first, today.year + 1))


def parse_user(payload: object) -> tuple[date, dict[date, int], dict[str, int]]:
    """Return (account creation date, contributions per day, summary stats) from a GraphQL response."""
    if not isinstance(payload, dict):
        raise SyncError("GitHub returned an unexpected response")
    errors = payload.get("errors")
    if errors:
        first = errors[0] if isinstance(errors, list) and errors else {}
        raise SyncError(f"GitHub error: {first.get('message', 'unknown error') if isinstance(first, dict) else 'unknown error'}")
    user = (payload.get("data") or {}).get("user")
    if not isinstance(user, dict):
        raise SyncError("GitHub user not found")
    collection = user["contributionsCollection"]
    counts: dict[date, int] = {}
    for week in collection["contributionCalendar"]["weeks"]:
        for day in week["contributionDays"]:
            if day["contributionCount"] > 0:
                counts[date.fromisoformat(day["date"])] = int(day["contributionCount"])
    stats = {
        "contributions": int(collection["contributionCalendar"]["totalContributions"]),
        "commits": int(collection["totalCommitContributions"]),
        "pull_requests": int(collection["totalPullRequestContributions"]),
        "issues": int(collection["totalIssueContributions"]),
        "reviews": int(collection["totalPullRequestReviewContributions"]),
        "private_contributions": int(collection["restrictedContributionsCount"]),
    }
    created = datetime.fromisoformat(str(user["createdAt"])).date()
    return created, counts, stats


async def _fetch(client: httpx.AsyncClient, login: str, start: date, end: date) -> object:
    response = await client.post(
        GRAPHQL_URL,
        json={"query": QUERY, "variables": {"login": login, "from": f"{start.isoformat()}T00:00:00Z", "to": f"{end.isoformat()}T23:59:59Z"}},
    )
    if response.status_code == 401:
        raise SyncError("GitHub rejected the token (401). Check GITHUB_TOKEN.")
    response.raise_for_status()
    return response.json()


async def sync_github(
    session: Session,
    *,
    full_history: bool,
    previous_years: dict[str, object] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> tuple[int, dict[str, object]]:
    """Sync the GitHub contribution calendar (public, plus private when the GitHub profile setting allows it).

    Stores the rolling last-12-months summary and a summary per calendar year, so the site can show any year
    since the account was created. Years that are not refetched keep their previously stored summary.
    """
    settings = get_settings()
    if not settings.github_token:
        raise SyncError("GITHUB_TOKEN is not set. The GitHub contribution calendar needs a token.")
    login = settings.github_username
    today = datetime.now(UTC).date()
    rolling_start = today - timedelta(days=ROLLING_DAYS - 1)
    headers = {"Authorization": f"Bearer {settings.github_token}", "Accept": "application/vnd.github+json"}
    years: dict[str, object] = dict(previous_years or {})
    async with httpx.AsyncClient(timeout=20.0, headers=headers, transport=transport) as client:
        created, counts, rolling = parse_user(await _fetch(client, login, rolling_start, today))
        replace_window(session, "github", "coding", rolling_start, today, counts)
        for year in years_to_fetch(created, today, full_history=full_history or not years):
            start, end = date(year, 1, 1), date(year, 12, 31)
            _, year_counts, year_stats = parse_user(await _fetch(client, login, start, end))
            replace_window(session, "github", "coding", start, end, year_counts)
            years[str(year)] = year_stats
    years = {year: stats for year, stats in years.items() if int(year) >= created.year}
    active_days = sum(1 for _ in counts)
    return active_days, {**rolling, "since": created.isoformat(), "first_year": created.year, "years": years}