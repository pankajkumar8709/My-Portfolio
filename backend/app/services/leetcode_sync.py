import json
from datetime import UTC, date, datetime

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.activity_store import SyncError, replace_window

GRAPHQL_URL = "https://leetcode.com/graphql"
HEADERS = {"Referer": "https://leetcode.com", "User-Agent": "Mozilla/5.0 (portfolio-sync)", "Content-Type": "application/json"}
PROFILE_QUERY = """
query($username: String!) {
  matchedUser(username: $username) {
    username
    profile { ranking }
    submitStats { acSubmissionNum { difficulty count } }
    userCalendar { activeYears streak totalActiveDays }
  }
}
"""
YEAR_QUERY = """
query($username: String!, $year: Int) {
  matchedUser(username: $username) { userCalendar(year: $year) { submissionCalendar } }
}
"""


def parse_submission_calendar(raw: object) -> dict[date, int]:
    """Convert LeetCode's JSON map of unix timestamp to submission count into per-day counts (UTC days)."""
    if not isinstance(raw, str):
        raise SyncError("LeetCode returned no submission calendar")
    counts: dict[date, int] = {}
    for stamp, count in json.loads(raw).items():
        day = datetime.fromtimestamp(int(stamp), UTC).date()
        counts[day] = counts.get(day, 0) + int(count)
    return counts


def parse_profile(payload: object) -> tuple[list[int], dict[str, object]]:
    if not isinstance(payload, dict):
        raise SyncError("LeetCode returned an unexpected response")
    user = (payload.get("data") or {}).get("matchedUser")
    if not isinstance(user, dict):
        raise SyncError("LeetCode user not found. Check LEETCODE_USERNAME.")
    solved = {item["difficulty"].lower(): int(item["count"]) for item in user["submitStats"]["acSubmissionNum"]}
    stats: dict[str, object] = {
        "solved": solved.get("all", 0),
        "easy": solved.get("easy", 0),
        "medium": solved.get("medium", 0),
        "hard": solved.get("hard", 0),
        "ranking": user["profile"]["ranking"],
    }
    years = sorted(int(year) for year in user["userCalendar"]["activeYears"])
    if years:
        stats["first_year"] = years[0]
    return years, stats


async def _post(client: httpx.AsyncClient, query: str, variables: dict[str, object]) -> object:
    response = await client.post(GRAPHQL_URL, json={"query": query, "variables": variables})
    response.raise_for_status()
    return response.json()


async def sync_leetcode(session: Session, *, transport: httpx.AsyncBaseTransport | None = None) -> tuple[int, dict[str, object]]:
    """Sync LeetCode submissions per day. The calendar counts all submissions, not only accepted ones."""
    username = get_settings().leetcode_username
    if not username:
        raise SyncError("LEETCODE_USERNAME is not set.")
    active_days = 0
    async with httpx.AsyncClient(timeout=20.0, headers=HEADERS, transport=transport) as client:
        years, stats = parse_profile(await _post(client, PROFILE_QUERY, {"username": username}))
        for year in years:
            payload = await _post(client, YEAR_QUERY, {"username": username, "year": year})
            user = payload.get("data", {}).get("matchedUser") if isinstance(payload, dict) else None
            if not isinstance(user, dict):
                raise SyncError(f"LeetCode returned no calendar for {year}")
            counts = parse_submission_calendar(user["userCalendar"]["submissionCalendar"])
            active_days += replace_window(session, "leetcode", "dsa", date(year, 1, 1), date(year, 12, 31), counts)
    return active_days, stats