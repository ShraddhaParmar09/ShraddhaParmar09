"""Generate the Cosmic Bento GitHub Statistics & Streak HUD SVG from live GraphQL data.

Authenticates using PROFILE_READ_TOKEN (never the default GITHUB_TOKEN) so
repository, contribution, streak, and cadence metrics stay up to date automatically.
Never writes fabricated values or overwrites an existing SVG if the API call fails.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"

STATS_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        isPrivate
        primaryLanguage {
          name
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

LANG_COLORS = ["#22D3EE", "#FB923C", "#818CF8", "#34D399"]


def fetch_github_stats(login: str, token: str) -> dict:
    """Fetch profile repository and contribution calendar metrics via GraphQL."""
    payload = json.dumps(
        {"query": STATS_QUERY, "variables": {"login": login}}
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"{login}-profile-stats-hud-svg",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            status = getattr(resp, "status", 200)
            raw_body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"GitHub GraphQL HTTP error: {exc.code}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL network error: {exc.reason}") from None

    if status != 200:
        raise RuntimeError(f"Unexpected HTTP status from GitHub GraphQL: {status}")

    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Invalid JSON response from GitHub GraphQL") from exc

    if data.get("errors"):
        first_msg = data["errors"][0].get("message", "Unknown GraphQL error")
        raise RuntimeError(f"GitHub GraphQL returned error: {first_msg}")

    user = (data.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{login}' not found in GraphQL response")

    calendar = (user.get("contributionsCollection") or {}).get("contributionCalendar")
    if not calendar or not calendar.get("weeks"):
        raise RuntimeError("Contribution calendar data is missing or empty")

    return user


def _day_label(count: int) -> str:
    return "1 Day" if count == 1 else f"{count} Days"


def _format_short_date(date_str: str) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def _format_streak_range(start: str | None, end: str | None) -> str:
    if not start or not end:
        return "No active streak"
    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d")
    if s == e:
        return f"{s.strftime('%b')} {s.day}, {s.year}"
    if s.year == e.year and s.month == e.month:
        return f"{s.strftime('%b')} {s.day} – {s.strftime('%b')} {e.day}, {e.year}"
    if s.year == e.year:
        return f"{s.strftime('%b')} {s.day} – {e.strftime('%b')} {e.day}, {e.year}"
    return f"{s.strftime('%b')} {s.day}, {s.year} – {e.strftime('%b')} {e.day}, {e.year}"


def _compute_metrics(user: dict) -> dict:
    created_dt = datetime.strptime(user["createdAt"][:10], "%Y-%m-%d")
    joined_str = created_dt.strftime("Joined %b %Y")

    repos_obj = user.get("repositories") or {}
    repo_nodes = repos_obj.get("nodes") or []
    repo_count = int(repos_obj.get("totalCount") or len(repo_nodes))
    has_private_repos = any(node.get("isPrivate") for node in repo_nodes)

    lang_counts: Counter[str] = Counter()
    for node in repo_nodes:
        lang = (node.get("primaryLanguage") or {}).get("name")
        if lang:
            lang_counts[lang] += 1

    calendar = user["contributionsCollection"]["contributionCalendar"]
    total_contributions = int(calendar["totalContributions"])
    weeks = calendar["weeks"]

    days = [
        {
            "date": d["date"],
            "count": int(d["contributionCount"]),
        }
        for week in weeks
        for d in week.get("contributionDays", [])
        if d.get("date")
    ]
    days.sort(key=lambda item: item["date"])

    active_days = sum(1 for d in days if d["count"] > 0)

    longest_streak = 0
    cur_run = 0
    for d in days:
        if d["count"] > 0:
            cur_run += 1
            if cur_run > longest_streak:
                longest_streak = cur_run
        else:
            cur_run = 0

    current_streak = 0
    streak_start = None
    streak_end = None
    idx = len(days) - 1
    if idx > 0 and days[idx]["count"] == 0 and days[idx - 1]["count"] > 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        if streak_end is None:
            streak_end = days[idx]["date"]
        streak_start = days[idx]["date"]
        current_streak += 1
        idx -= 1

    nonzero_days = [d for d in days if d["count"] > 0]
    if nonzero_days:
        max_count = max(d["count"] for d in nonzero_days)
        peak_dates = [d["date"] for d in nonzero_days if d["count"] == max_count]
        noun = "contribution" if max_count == 1 else "contributions"
        if len(peak_dates) == 1:
            peak_text = f"{max_count} {noun} on {_format_short_date(peak_dates[0])}"
        else:
            p1 = datetime.strptime(peak_dates[-2], "%Y-%m-%d")
            p2 = datetime.strptime(peak_dates[-1], "%Y-%m-%d")
            if p1.year == p2.year:
                peak_text = (
                    f"{max_count} {noun} ({p1.strftime('%b')} {p1.day} &amp; "
                    f"{p2.strftime('%b')} {p2.day}, {p2.year})"
                )
            else:
                peak_text = (
                    f"{max_count} {noun} ({_format_short_date(peak_dates[-2])} &amp; "
                    f"{_format_short_date(peak_dates[-1])})"
                )
    else:
        peak_text = "No activity recorded in range"

    # Weekly cadence across the most recent 14 weeks
    recent_weeks = weeks[-14:] if len(weeks) >= 14 else weeks
    weekly_series = []
    for w in recent_weeks:
        w_days = w.get("contributionDays", [])
        if not w_days:
            continue
        w_sum = sum(int(d["contributionCount"]) for d in w_days)
        weekly_series.append(
            {
                "date": w_days[-1]["date"],
                "count": w_sum,
            }
        )

    return {
        "joined_str": joined_str,
        "repo_count": repo_count,
        "has_private_repos": has_private_repos,
        "lang_counts": lang_counts,
        "total_contributions": total_contributions,
        "active_days": active_days,
        "current_streak": current_streak,
        "streak_range": _format_streak_range(streak_start, streak_end),
        "longest_streak": longest_streak,
        "peak_text": peak_text,
        "weekly_series": weekly_series,
    }


def _render_language_bar(lang_counts: Counter[str]) -> tuple[str, str]:
    if not lang_counts:
        return (
            "No primary languages yet",
            '<rect x="18" y="148" width="352" height="7" rx="3.5" fill="#1E1B4B"/>',
        )

    top_items = lang_counts.most_common(3)
    other_count = sum(cnt for _, cnt in lang_counts.most_common()[3:])
    if other_count > 0:
        top_items.append(("Other", other_count))

    summary_parts = [f"{escape(name)} ({cnt})" for name, cnt in top_items[:3]]
    summary_text = " · ".join(summary_parts)

    total_repos = sum(cnt for _, cnt in top_items)
    total_w = 352.0
    gap = 4.0 if len(top_items) > 1 else 0.0
    usable_w = total_w - gap * (len(top_items) - 1)

    bars = ['<rect x="18" y="148" width="352" height="7" rx="3.5" fill="#1E1B4B"/>']
    cursor_x = 18.0
    for idx, (_, cnt) in enumerate(top_items):
        if idx == len(top_items) - 1:
            seg_w = max(6.0, (18.0 + total_w) - cursor_x)
        else:
            seg_w = max(8.0, usable_w * (cnt / total_repos))
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        bars.append(
            f'<rect x="{cursor_x:.1f}" y="148" width="{seg_w:.1f}" height="7" rx="3.5" fill="{color}"/>'
        )
        cursor_x += seg_w + gap

    return summary_text, "".join(bars)


def _render_sparkline(weekly_series: list[dict]) -> tuple[str, str, str, str]:
    if not weekly_series:
        path = "M18 46 L442 46"
        return path, path.replace(" ", ","), "", ""

    x_start = 18.0
    x_end = 442.0
    y_base = 46.0
    y_top = 12.0
    max_val = max(1, max(pt["count"] for pt in weekly_series))

    n = len(weekly_series)
    coords: list[tuple[float, float, dict]] = []
    for i, pt in enumerate(weekly_series):
        x = x_start if n == 1 else x_start + (x_end - x_start) * (i / (n - 1))
        y = y_base - (pt["count"] / max_val) * (y_base - y_top)
        coords.append((x, y, pt))

    path_d = " ".join(
        f"{'M' if i == 0 else 'L'}{x:.1f} {y:.1f}" for i, (x, y, _) in enumerate(coords)
    )
    motion_path = " ".join(
        f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y, _) in enumerate(coords)
    )

    peak_idx = max(range(len(coords)), key=lambda i: coords[i][2]["count"])
    px, py, _ = coords[peak_idx]
    lx, ly, _ = coords[-1]
    nodes_svg = f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="#FB923C" filter="url(#gshGlow)"/>'
    if peak_idx != len(coords) - 1:
        nodes_svg += f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.8" fill="#34D399" filter="url(#gshGlow)"/>'

    month_labels: list[str] = []
    seen_ym: set[tuple[int, int]] = set()
    last_mx = -99.0
    for idx, (x, _, pt) in enumerate(coords):
        dt = datetime.strptime(pt["date"], "%Y-%m-%d")
        ym = (dt.year, dt.month)
        if ym not in seen_ym and (x - last_mx) >= 52:
            seen_ym.add(ym)
            is_last = idx >= len(coords) - 3
            fill = "#A5F3FC" if is_last else "#94A3B8"
            weight = ' font-weight="700"' if is_last else ""
            clamped_x = min(426.0, max(18.0, x))
            month_labels.append(
                f'<text x="{clamped_x:.1f}" y="60" fill="{fill}" font-family="Inter, sans-serif" '
                f'font-size="10.5"{weight}>{dt.strftime("%b")}</text>'
            )
            last_mx = clamped_x

    return path_d, motion_path, nodes_svg, "".join(month_labels)


def render_stats_hud_svg(user: dict, login: str) -> str:
    """Render the dark-indigo bento GitHub Telemetry & Animated Streak HUD SVG."""
    m = _compute_metrics(user)
    safe_login = escape(login)
    repo_label = "PUBLIC REPOS" if not m["has_private_repos"] else "REPOSITORIES"
    profile_scope = "Public Profile" if not m["has_private_repos"] else "GitHub Profile"
    lang_summary, lang_bars = _render_language_bar(m["lang_counts"])
    spark_d, spark_motion, spark_nodes, month_labels = _render_sparkline(m["weekly_series"])

    current_streak_txt = _day_label(m["current_streak"])
    longest_streak_txt = _day_label(m["longest_streak"])
    active_days_txt = _day_label(m["active_days"])

    desc = (
        f"Animated dark-indigo bento HUD displaying live GitHub metrics for {safe_login}: "
        f"{m['repo_count']} repositories, {m['total_contributions']:,} contributions over the last year, "
        f"{current_streak_txt} current streak, and {longest_streak_txt} longest streak."
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="820" height="344" viewBox="0 0 820 344" role="img" aria-labelledby="gsh-title gsh-desc">
  <title id="gsh-title">GitHub Telemetry &amp; Animated Streak — {safe_login}</title>
  <desc id="gsh-desc">{desc}</desc>
  <defs>
    <linearGradient id="streakFlame" x1="0.5" y1="0" x2="0.5" y2="1">
      <stop offset="0" stop-color="#FDE68A"/>
      <stop offset="0.5" stop-color="#FB923C"/>
      <stop offset="1" stop-color="#EA580C"/>
    </linearGradient>
    <filter id="gshGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect x="1" y="1" width="818" height="342" rx="16" fill="#070918" stroke="#2E2A72" stroke-width="1.2"/>

  <!-- TOP LEFT: PROFILE & REPO TELEMETRY (388 x 176) -->
  <g transform="translate(20 20)">
    <rect width="388" height="176" rx="12" fill="#0C0F24" stroke="#232052"/>
    <text x="18" y="24" fill="#22D3EE" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.2">@{safe_login}</text>
    <text x="370" y="24" text-anchor="end" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11">{escape(m['joined_str'])} · {profile_scope}</text>

    <rect x="18" y="42" width="168" height="62" rx="9" fill="#070918" stroke="#2E2A72"/>
    <text x="32" y="64" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">{repo_label}</text>
    <text x="32" y="92" fill="#22D3EE" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="24" font-weight="800">{m['repo_count']}</text>

    <rect x="202" y="42" width="168" height="62" rx="9" fill="#070918" stroke="#2E2A72"/>
    <text x="216" y="64" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">CONTRIBUTIONS (1Y)</text>
    <text x="216" y="92" fill="#A5B4FC" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="24" font-weight="800">{m['total_contributions']:,}</text>

    <text x="18" y="136" fill="#CBD5E1" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="12.5" font-weight="600">Language Mix</text>
    <text x="370" y="136" text-anchor="end" fill="#94A3B8" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="12">{lang_summary}</text>
    {lang_bars}
  </g>

  <!-- TOP RIGHT: ANIMATED STREAK COUNTER & FLAME (378 x 176) -->
  <g transform="translate(422 20)">
    <rect width="378" height="176" rx="12" fill="#0C0F24" stroke="#232052"/>
    <text x="18" y="24" fill="#FDBA74" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.2">STREAK COUNTER</text>

    <!-- Animated Gauge -->
    <g transform="translate(96 102)">
      <circle r="52" fill="none" stroke="#1E1B4B" stroke-width="7"/>
      <circle r="52" fill="none" stroke="#FB923C" stroke-width="4.5" stroke-dasharray="210 120" stroke-linecap="round">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="12s" repeatCount="indefinite"/>
      </circle>
      <circle r="41" fill="none" stroke="#22D3EE" stroke-opacity="0.6" stroke-width="1.4" stroke-dasharray="9 6">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="8s" repeatCount="indefinite"/>
      </circle>

      <g transform="translate(0 -29)" filter="url(#gshGlow)">
        <path d="M0 -12 C5 -4 8.5 0 6.5 5.5 C5.5 9.5 3.2 12 0 12 C-3.2 12 -5.5 9.5 -6.5 5.5 C-8.5 0 -4.2 -4.2 -2 -7.5 C-1 -4.2 1 -3.2 0 -12 Z" fill="url(#streakFlame)">
          <animateTransform attributeName="transform" type="scale" values="1;1.16;0.95;1" dur="1.6s" repeatCount="indefinite"/>
        </path>
      </g>

      <text y="6" text-anchor="middle" fill="#F8FAFC" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="24" font-weight="800">
        {current_streak_txt}
        <animate attributeName="opacity" values="1;0.75;1" dur="2.2s" repeatCount="indefinite"/>
      </text>
      <text y="23" text-anchor="middle" fill="#FDBA74" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="9.5" font-weight="700">CURRENT</text>
    </g>

    <g transform="translate(174 42)" font-family="Inter, 'Segoe UI', Arial, sans-serif">
      <rect width="186" height="36" rx="8" fill="#070918" stroke="#2E2A72"/>
      <text x="12" y="15" fill="#94A3B8" font-size="10" font-weight="700">WINDOW</text>
      <text x="12" y="30" fill="#F8FAFC" font-size="12.5" font-weight="700">{escape(m['streak_range'])}</text>

      <rect y="42" width="186" height="36" rx="8" fill="#070918" stroke="#2E2A72"/>
      <text x="12" y="57" fill="#94A3B8" font-size="10" font-weight="700">LONGEST STREAK</text>
      <text x="12" y="72" fill="#FDBA74" font-size="13" font-weight="700">{longest_streak_txt}</text>

      <rect y="84" width="186" height="36" rx="8" fill="#070918" stroke="#2E2A72"/>
      <text x="12" y="99" fill="#94A3B8" font-size="10" font-weight="700">ACTIVE DAYS (1Y)</text>
      <text x="12" y="114" fill="#22D3EE" font-size="13" font-weight="700">{active_days_txt}</text>
    </g>
  </g>

  <!-- BOTTOM ROW: ANIMATED ACTIVITY CADENCE & PEAK (780 x 114) -->
  <g transform="translate(20 210)">
    <rect width="780" height="114" rx="12" fill="#0C0F24" stroke="#232052"/>
    <text x="18" y="23" fill="#A5B4FC" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.2">14-WEEK ACTIVITY PULSE</text>

    <g transform="translate(18 34)">
      <rect width="460" height="66" rx="8" fill="#070918" stroke="#2E2A72" stroke-width="0.9"/>
      <line x1="14" y1="12" x2="446" y2="12" stroke="#1E1B4B" stroke-width="1"/>
      <line x1="14" y1="29" x2="446" y2="29" stroke="#1E1B4B" stroke-width="1"/>
      <line x1="14" y1="46" x2="446" y2="46" stroke="#1E1B4B" stroke-width="1"/>

      <path d="{spark_d}" fill="none" stroke="#22D3EE" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
      <circle r="4" fill="#FB923C" filter="url(#gshGlow)">
        <animateMotion dur="4s" repeatCount="indefinite" path="{spark_motion}"/>
      </circle>

      {spark_nodes}
      {month_labels}
    </g>

    <g transform="translate(496 34)" font-family="Inter, 'Segoe UI', Arial, sans-serif">
      <rect width="266" height="66" rx="8" fill="#070918" stroke="#2E2A72"/>
      <text x="16" y="25" fill="#34D399" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11" font-weight="700">PEAK ACTIVITY DAY</text>
      <text x="16" y="48" fill="#F8FAFC" font-size="13.5" font-weight="700">{m['peak_text']}</text>
    </g>
  </g>
</svg>
"""
    ET.fromstring(svg)
    return svg


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".tmp-stats-", suffix=".svg", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--login",
        default=os.environ.get("GITHUB_USERNAME", "ShraddhaParmar09"),
        help="GitHub username whose profile stats to query.",
    )
    parser.add_argument(
        "--output",
        default="assets/illustrations/github-stats-hud.svg",
        help="Output SVG file path.",
    )
    parser.add_argument(
        "--skip-if-missing",
        action="store_true",
        help="Exit 0 without writing if PROFILE_READ_TOKEN is not configured.",
    )
    args = parser.parse_args(argv)

    token = os.environ.get("PROFILE_READ_TOKEN", "").strip()
    if not token:
        msg = (
            "PROFILE_READ_TOKEN is not configured. Skipping Stats HUD generation so no "
            "fabricated or unauthenticated data is written."
        )
        if args.skip_if_missing:
            print(f"::notice::{msg}")
            return 0
        print(f"Error: {msg}", file=sys.stderr)
        return 1

    try:
        user = fetch_github_stats(args.login, token)
        svg = render_stats_hud_svg(user, args.login)
    except Exception as exc:
        print(
            f"Error generating GitHub Stats HUD SVG (existing file preserved): {exc}",
            file=sys.stderr,
        )
        return 1

    output_path = Path(args.output)
    if output_path.exists() and output_path.read_text(encoding="utf-8") == svg:
        print("GitHub Stats HUD SVG is already up to date.")
        return 0

    atomic_write(output_path, svg)
    print(f"Updated {output_path} for @{args.login}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
