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
            '<rect x="18" y="48" width="386" height="6" rx="3" fill="#1E1B4B"/>',
        )

    top_items = lang_counts.most_common(3)
    other_count = sum(cnt for _, cnt in lang_counts.most_common()[3:])
    if other_count > 0:
        top_items.append(("Other", other_count))

    summary_parts = [f"{escape(name)} ({cnt})" for name, cnt in top_items[:3]]
    summary_text = " · ".join(summary_parts)

    total_repos = sum(cnt for _, cnt in top_items)
    total_w = 386.0
    gap = 4.0 if len(top_items) > 1 else 0.0
    usable_w = total_w - gap * (len(top_items) - 1)

    bars = ['<rect x="18" y="48" width="386" height="6" rx="3" fill="#1E1B4B"/>']
    cursor_x = 18.0
    for idx, (_, cnt) in enumerate(top_items):
        if idx == len(top_items) - 1:
            seg_w = max(6.0, (18.0 + total_w) - cursor_x)
        else:
            seg_w = max(8.0, usable_w * (cnt / total_repos))
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        bars.append(
            f'<rect x="{cursor_x:.1f}" y="48" width="{seg_w:.1f}" height="6" rx="3" fill="{color}"/>'
        )
        cursor_x += seg_w + gap

    return summary_text, "".join(bars)


def _render_sparkline(weekly_series: list[dict]) -> tuple[str, str, str, str]:
    if not weekly_series:
        path = "M24 76 L476 76"
        return path, path.replace(" ", ","), "", ""

    x_start = 24.0
    x_end = 476.0
    y_base = 76.0
    y_top = 22.0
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
    nodes_svg = f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.8" fill="#FB923C" filter="url(#gshGlow)"/>'
    if peak_idx != len(coords) - 1:
        nodes_svg += f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4.4" fill="#34D399" filter="url(#gshGlow)"/>'

    month_labels: list[str] = []
    seen_ym: set[tuple[int, int]] = set()
    last_mx = -99.0
    for idx, (x, _, pt) in enumerate(coords):
        dt = datetime.strptime(pt["date"], "%Y-%m-%d")
        ym = (dt.year, dt.month)
        if ym not in seen_ym and (x - last_mx) >= 56:
            seen_ym.add(ym)
            is_last = idx >= len(coords) - 3
            fill = "#A5F3FC" if is_last else "#94A3B8"
            weight = ' font-weight="700"' if is_last else ""
            clamped_x = min(456.0, max(24.0, x))
            month_labels.append(
                f'<text x="{clamped_x:.1f}" y="95" fill="{fill}" font-family="Inter, sans-serif" '
                f'font-size="11"{weight}>{dt.strftime("%b")}</text>'
            )
            last_mx = clamped_x

    return path_d, motion_path, nodes_svg, "".join(month_labels)


def render_stats_hud_svg(user: dict, login: str) -> str:
    """Render the minimal dark-indigo bento GitHub Telemetry SVG."""
    m = _compute_metrics(user)
    safe_login = escape(login)
    repo_label = "REPOS" if m["has_private_repos"] else "PUBLIC REPOS"
    lang_summary, lang_bars = _render_language_bar(m["lang_counts"])

    current_streak_txt = f"{m['current_streak']}d"
    longest_streak_txt = f"{m['longest_streak']}d"
    active_days_txt = f"{m['active_days']}d"

    desc = (
        f"Minimal bento GitHub telemetry for {safe_login}: "
        f"{m['repo_count']} repositories, {m['total_contributions']:,} contributions over the last year, "
        f"{_day_label(m['current_streak'])} current streak, and {_day_label(m['longest_streak'])} longest streak."
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="218" viewBox="0 0 900 218" role="img" aria-labelledby="gsh-title gsh-desc">
  <title id="gsh-title">GitHub Telemetry — {safe_login}</title>
  <desc id="gsh-desc">{desc}</desc>

  <rect x="1" y="1" width="898" height="216" rx="16" fill="#070918" stroke="#2E2A72" stroke-width="1.2"/>

  <!-- Top Header Bar -->
  <text x="22" y="27" fill="#A5B4FC" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.2">@{safe_login}</text>
  <text x="878" y="27" text-anchor="end" fill="#64748B" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11">{escape(m['joined_str'])} · {escape(m['streak_range'])}</text>

  <!-- Row 1: 4 Minimal Stat Tiles -->
  <g transform="translate(20 42)">
    <rect width="204" height="74" rx="10" fill="#0C0F24" stroke="#232052"/>
    <text x="16" y="24" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1">{repo_label}</text>
    <text x="16" y="56" fill="#22D3EE" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="25" font-weight="800">{m['repo_count']}</text>

    <rect x="218" width="204" height="74" rx="10" fill="#0C0F24" stroke="#232052"/>
    <text x="234" y="24" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1">TOTAL (1Y)</text>
    <text x="234" y="56" fill="#F8FAFC" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="25" font-weight="800">{m['total_contributions']:,}</text>

    <rect x="436" width="204" height="74" rx="10" fill="#0C0F24" stroke="#232052"/>
    <text x="452" y="24" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1">STREAK NOW</text>
    <text x="452" y="56" fill="#FB923C" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="25" font-weight="800">{current_streak_txt}</text>

    <rect x="654" width="206" height="74" rx="10" fill="#0C0F24" stroke="#232052"/>
    <text x="670" y="24" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1">LONGEST</text>
    <text x="670" y="56" fill="#A5B4FC" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="25" font-weight="800">{longest_streak_txt}</text>
  </g>

  <!-- Row 2: Active Days + Peak Day (Left) & Language Mix (Right) -->
  <g transform="translate(20 128)">
    <rect width="422" height="70" rx="10" fill="#0C0F24" stroke="#232052"/>
    <text x="18" y="24" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1">CADENCE &amp; PEAK</text>
    <text x="18" y="50" fill="#F8FAFC" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="14" font-weight="600"><tspan fill="#34D399" font-weight="700">{active_days_txt} active</tspan> · Peak: {m['peak_text']}</text>

    <rect x="436" width="424" height="70" rx="10" fill="#0C0F24" stroke="#232052"/>
    <text x="454" y="24" fill="#94A3B8" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1">LANGUAGE MIX</text>
    <text x="840" y="24" text-anchor="end" fill="#CBD5E1" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="12" font-weight="600">{lang_summary}</text>
    <g transform="translate(436 0)">{lang_bars}</g>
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
