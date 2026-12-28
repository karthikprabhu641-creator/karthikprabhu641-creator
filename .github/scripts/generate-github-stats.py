from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


USERNAME = os.environ.get("GITHUB_USERNAME", "karthikprabhu641-creator")
TOKEN = os.environ.get("GITHUB_TOKEN")
OUTPUT = Path("assets/github-stats.svg")

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""

BACKGROUND = "#080808"
PANEL = "#101010"
EDGE = "#302016"
ORANGE = "#FF741C"
AMBER = "#FF9A52"
MUTED = "#999999"
TEXT = "#F5F1ED"


def fetch_profile_data() -> dict:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is required to generate profile statistics.")

    now = datetime.now(timezone.utc)
    from_time = now - timedelta(days=365)
    request_body = {
        "query": QUERY,
        "variables": {
            "login": USERNAME,
            "from": from_time.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "to": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
        },
    }
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps(request_body).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "karthik-profile-stats",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL request failed ({error.code}): {details}") from error
    except URLError as error:
        raise RuntimeError(f"Could not reach GitHub GraphQL: {error.reason}") from error

    if data.get("errors"):
        messages = "; ".join(item.get("message", "Unknown GraphQL error")
                             for item in data["errors"])
        raise RuntimeError(f"GitHub GraphQL returned errors: {messages}")
    user = data.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub returned no public profile for {USERNAME}.")
    return user


def summarize(user: dict) -> dict:
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [
        {
            "date": date.fromisoformat(day["date"]),
            "count": int(day["contributionCount"]),
        }
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    ]
    days.sort(key=lambda item: item["date"])

    longest = current = 0
    previous = None
    for item in days:
        if item["count"] > 0:
            current = current + 1 if previous == item["date"] - timedelta(days=1) else 1
            longest = max(longest, current)
        else:
            current = 0
        previous = item["date"]

    today = datetime.now(timezone.utc).date()
    current_streak = 0
    if days:
        last_index = len(days) - 1
        if days[last_index]["date"] == today and days[last_index]["count"] == 0:
            last_index -= 1
        expected = days[last_index]["date"] if last_index >= 0 else None
        for item in reversed(days[:last_index + 1]):
            if item["count"] == 0 or item["date"] != expected:
                break
            current_streak += 1
            expected -= timedelta(days=1)

    language_bytes: dict[str, int] = defaultdict(int)
    stars = 0
    repositories = user["repositories"]["nodes"]
    for repository in repositories:
        stars += int(repository["stargazerCount"])
        for edge in repository["languages"]["edges"]:
            language_bytes[edge["node"]["name"]] += int(edge["size"])

    weeks: dict[tuple[int, int], int] = defaultdict(int)
    for item in days:
        iso = item["date"].isocalendar()
        weeks[(iso.year, iso.week)] += item["count"]

    return {
        "contributions": int(calendar["totalContributions"]),
        "current_streak": current_streak,
        "longest_streak": longest,
        "stars": stars,
        "languages": sorted(language_bytes.items(), key=lambda entry: entry[1],
                             reverse=True)[:5],
        "weeks": list(weeks.values())[-52:],
    }


def text(x: int, y: int, value: str, size: int, color: str,
         weight: int = 400) -> str:
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-family="Cascadia Code,'
        f'Consolas,monospace" font-size="{size}" font-weight="{weight}">'
        f'{escape(value)}</text>'
    )


def day_label(value: int) -> str:
    return f"{value} DAY" if value == 1 else f"{value} DAYS"


def render_svg(stats: dict) -> str:
    width, height = 1200, 400
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        "<title id=\"title\">Karthik Prabhu GitHub signal report</title>",
        "<desc id=\"description\">Contributions and streak for the last year, "
        "public stars, top languages, and weekly activity.</desc>",
        f'<rect width="{width}" height="{height}" rx="16" fill="{BACKGROUND}"/>',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="15" '
        f'fill="none" stroke="{EDGE}"/>',
        text(32, 38, "GITHUB SIGNAL / LAST 12 MONTHS", 14, AMBER, 700),
        text(width - 32, 38, USERNAME.upper(), 11, MUTED, 400),
    ]

    cards = [
        ("CONTRIBUTIONS", f"{stats['contributions']:,}", "12 MONTH WINDOW"),
        ("CURRENT STREAK", day_label(stats["current_streak"]), "ACTIVE RUN"),
        ("LONGEST STREAK", day_label(stats["longest_streak"]), "12 MONTH WINDOW"),
        ("PUBLIC STARS", f"{stats['stars']:,}", "ACROSS OWNED REPOS"),
    ]
    card_y, card_w, card_h, gap = 58, 270, 94, 18
    for index, (label, value, caption) in enumerate(cards):
        x = 32 + index * (card_w + gap)
        parts.append(
            f'<rect x="{x}" y="{card_y}" width="{card_w}" height="{card_h}" '
            f'rx="10" fill="{PANEL}" stroke="{EDGE}"/>'
        )
        parts.append(text(x + 16, card_y + 25, label, 10, MUTED, 600))
        parts.append(text(x + 16, card_y + 59, value, 25, TEXT, 700))
        parts.append(text(x + 16, card_y + 80, caption, 9, ORANGE, 500))

    left_x, panel_y, panel_w, panel_h = 32, 170, 492, 196
    right_x, right_w = 542, 626
    parts.extend([
        f'<rect x="{left_x}" y="{panel_y}" width="{panel_w}" height="{panel_h}" '
        f'rx="10" fill="{PANEL}" stroke="{EDGE}"/>',
        f'<rect x="{right_x}" y="{panel_y}" width="{right_w}" height="{panel_h}" '
        f'rx="10" fill="{PANEL}" stroke="{EDGE}"/>',
        text(left_x + 16, panel_y + 26, "LANGUAGE MATRIX", 11, AMBER, 700),
        text(right_x + 16, panel_y + 26, "WEEKLY ACTIVITY", 11, AMBER, 700),
    ])

    languages = stats["languages"]
    total_bytes = sum(amount for _, amount in languages) or 1
    if languages:
        max_bytes = max(amount for _, amount in languages)
        for index, (name, amount) in enumerate(languages):
            y = panel_y + 58 + index * 26
            ratio = amount / max_bytes
            percent = round(amount / total_bytes * 100)
            bar_width = int(270 * ratio)
            parts.extend([
                text(left_x + 16, y + 10, name, 10, TEXT, 500),
                f'<rect x="{left_x + 142}" y="{y}" width="270" height="9" '
                f'rx="4" fill="#26211D"/>',
                f'<rect x="{left_x + 142}" y="{y}" width="{bar_width}" height="9" '
                f'rx="4" fill="{ORANGE}"/>',
                text(left_x + 424, y + 10, f"{percent}%", 9, MUTED, 500),
            ])
    else:
        parts.append(text(left_x + 16, panel_y + 80,
                          "No public language data yet", 12, MUTED))

    values = stats["weeks"][-52:]
    chart_x, chart_y = right_x + 18, panel_y + 55
    chart_width, chart_height = right_w - 36, 105
    bar_gap = 3
    bar_width = max(3, (chart_width - bar_gap * max(len(values) - 1, 0))
                    // max(len(values), 1))
    max_week = max(values, default=0) or 1
    for index, count in enumerate(values):
        bar_height = max(3, int((count / max_week) * chart_height))
        x = chart_x + index * (bar_width + bar_gap)
        y = chart_y + chart_height - bar_height
        opacity = 0.3 + 0.7 * count / max_week if count else 0.18
        parts.append(
            f'<rect x="{x}" y="{y}" width="{bar_width}" height="{bar_height}" '
            f'rx="2" fill="{ORANGE}" opacity="{opacity:.2f}"/>'
        )
    parts.extend([
        text(chart_x, panel_y + 177, "52 WEEKS AGO", 9, MUTED),
        text(right_x + right_w - 98, panel_y + 177, "NOW", 9, MUTED),
        "</svg>",
    ])
    return "\n".join(parts)


def main() -> None:
    user = fetch_profile_data()
    stats = summarize(user)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_svg(stats), encoding="utf-8")
    print(f"Updated {OUTPUT}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, KeyError, ValueError, TypeError) as error:
        print(f"Could not generate profile statistics: {error}", file=sys.stderr)
        raise SystemExit(1) from error
