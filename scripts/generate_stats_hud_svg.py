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
            '<rect x="24" y="204" width="370" height="8" rx="4" fill="#1E1B4B"/>',
        )

    top_items = lang_counts.most_common(3)
    other_count = sum(cnt for _, cnt in lang_counts.most_common()[3:])
    if other_count > 0:
        top_items.append(("Other", other_count))

    summary_parts = [f"{escape(name)} ({cnt})" for name, cnt in top_items[:3]]
    summary_text = " · ".join(summary_parts)

    total_repos = sum(cnt for _, cnt in top_items)
    total_w = 370.0
    gap = 4.0 if len(top_items) > 1 else 0.0
    usable_w = total_w - gap * (len(top_items) - 1)

    bars = ['<rect x="24" y="204" width="370" height="8" rx="4" fill="#1E1B4B"/>']
    cursor_x = 24.0
    for idx, (_, cnt) in enumerate(top_items):
        if idx == len(top_items) - 1:
            seg_w = max(6.0, (24.0 + total_w) - cursor_x)
        else:
            seg_w = max(8.0, usable_w * (cnt / total_repos))
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        bars.append(
            f'<rect x="{cursor_x:.1f}" y="204" width="{seg_w:.1f}" height="8" rx="4" fill="{color}"/>'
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
    """Render the self-contained Cosmic Bento GitHub Statistics & Streak HUD SVG."""
    m = _compute_metrics(user)
    safe_login = escape(login)
    repo_label = "REPOSITORIES" if m["has_private_repos"] else "PUBLIC REPOS"
    profile_scope = "GitHub Profile" if m["has_private_repos"] else "Public Profile"
    lang_summary, lang_bars = _render_language_bar(m["lang_counts"])
    spark_d, spark_motion, spark_nodes, month_labels = _render_sparkline(m["weekly_series"])

    current_streak_txt = _day_label(m["current_streak"])
    longest_streak_txt = _day_label(m["longest_streak"])
    active_days_txt = _day_label(m["active_days"])

    desc = (
        f"Animated cosmic bento HUD displaying live GitHub metrics for {safe_login}: "
        f"{m['repo_count']} repositories, {m['total_contributions']:,} contributions over the last year, "
        f"{current_streak_txt} current streak, and {longest_streak_txt} longest streak."
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="424" viewBox="0 0 900 424" role="img" aria-labelledby="gsh-title gsh-desc">
  <title id="gsh-title">GitHub Statistics &amp; Streak HUD — {safe_login}</title>
  <desc id="gsh-desc">{desc}</desc>
  <defs>
    <linearGradient id="gshBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1E1B4B"/>
      <stop offset="0.55" stop-color="#2E2A72"/>
      <stop offset="1" stop-color="#4A4598"/>
    </linearGradient>
    <linearGradient id="gshCard" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0B0D24"/>
      <stop offset="1" stop-color="#16153D"/>
    </linearGradient>
    <linearGradient id="streakFlame" x1="0.5" y1="0" x2="0.5" y2="1">
      <stop offset="0" stop-color="#FDE68A"/>
      <stop offset="0.5" stop-color="#FB923C"/>
      <stop offset="1" stop-color="#EA580C"/>
    </linearGradient>
    <filter id="gshGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="gshShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#050614" flood-opacity="0.45"/>
    </filter>
  </defs>

  <rect x="1" y="1" width="898" height="422" rx="22" fill="url(#gshBg)" stroke="#A5A1E8" stroke-opacity="0.5" stroke-width="1.5"/>

  <!-- CARD 1: GITHUB OCTOCAT LOGO + PROFILE & REPO TELEMETRY (418 x 230) -->
  <g transform="translate(22 20)" filter="url(#gshShadow)">
    <path d="M16 0 H400 L418 18 V212 L400 230 H16 L0 214 V16 Z" fill="url(#gshCard)" stroke="#22D3EE" stroke-opacity="0.55" stroke-width="1.3"/>
    <path d="M0 34 V16 L16 0 H52" fill="none" stroke="#22D3EE" stroke-width="2.6" stroke-linecap="round"/>

    <g transform="translate(56 54)">
      <circle r="28" fill="none" stroke="#22D3EE" stroke-opacity="0.6" stroke-width="1.3" stroke-dasharray="14 6">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="16s" repeatCount="indefinite"/>
      </circle>
      <circle r="22" fill="#17163B" stroke="#818CF8" stroke-width="1.2"/>
      <g transform="translate(-11 -11) scale(1.1)" fill="#F8FAFC">
        <path fill-rule="evenodd" d="M10 0C4.477 0 0 4.484 0 10.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0110 4.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.203 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.942.359.31.678.921.678 1.856 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0020 10.017C20 4.484 15.522 0 10 0z"/>
      </g>
    </g>

    <g font-family="Inter, 'Segoe UI', Arial, sans-serif">
      <text x="100" y="42" fill="#22D3EE" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.4">GITHUB TELEMETRY</text>
      <text x="100" y="64" fill="#F8FAFC" font-size="18.5" font-weight="700">@{safe_login}</text>
      <text x="100" y="83" fill="#94A3B8" font-size="12.5">{escape(m['joined_str'])} · {profile_scope}</text>

      <rect x="24" y="102" width="176" height="58" rx="12" fill="#17163B" stroke="#22D3EE" stroke-opacity="0.4"/>
      <text x="38" y="124" fill="#94A3B8" font-size="11" font-weight="600">{repo_label}</text>
      <text x="38" y="149" fill="#22D3EE" font-size="22" font-weight="800">{m['repo_count']}</text>

      <rect x="218" y="102" width="176" height="58" rx="12" fill="#17163B" stroke="#818CF8" stroke-opacity="0.4"/>
      <text x="232" y="124" fill="#94A3B8" font-size="11" font-weight="600">CONTRIBUTIONS (1Y)</text>
      <text x="232" y="149" fill="#A5B4FC" font-size="22" font-weight="800">{m['total_contributions']:,}</text>

      <text x="24" y="191" fill="#CBD5E1" font-size="12.5" font-weight="600">Repo Languages</text>
      <text x="394" y="191" text-anchor="end" fill="#94A3B8" font-size="12">{lang_summary}</text>
      {lang_bars}
    </g>
  </g>

  <!-- CARD 2: ANIMATED STREAK GAUGE & FLAME (418 x 230) -->
  <g transform="translate(460 20)" filter="url(#gshShadow)">
    <path d="M16 0 H400 L418 18 V212 L400 230 H16 L0 214 V16 Z" fill="url(#gshCard)" stroke="#FB923C" stroke-opacity="0.6" stroke-width="1.3"/>
    <path d="M0 34 V16 L16 0 H52" fill="none" stroke="#FB923C" stroke-width="2.6" stroke-linecap="round"/>

    <text x="24" y="34" fill="#FDBA74" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.4">CONTRIBUTION STREAK</text>

    <g transform="translate(110 124)">
      <circle r="56" fill="none" stroke="#1E1B4B" stroke-width="8"/>
      <circle r="56" fill="none" stroke="#FB923C" stroke-width="5" stroke-dasharray="220 135" stroke-linecap="round">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="14s" repeatCount="indefinite"/>
      </circle>
      <circle r="45" fill="none" stroke="#22D3EE" stroke-opacity="0.55" stroke-width="1.3" stroke-dasharray="10 6">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="10s" repeatCount="indefinite"/>
      </circle>

      <g transform="translate(0 -32)" filter="url(#gshGlow)">
        <path d="M0 -13 C5 -5 9 0 7 6 C6 10 3.5 13 0 13 C-3.5 13 -6 10 -7 6 C-9 0 -4.5 -4.5 -2 -8 C-1 -4.5 1 -3.5 0 -13 Z" fill="url(#streakFlame)">
          <animateTransform attributeName="transform" type="scale" values="1;1.12;0.96;1" dur="1.8s" repeatCount="indefinite"/>
        </path>
      </g>

      <text y="6" text-anchor="middle" fill="#F8FAFC" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="26" font-weight="800">{current_streak_txt}</text>
      <text y="24" text-anchor="middle" fill="#FDBA74" font-family="Inter, 'Segoe UI', Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="0.4">CURRENT STREAK</text>
    </g>

    <g transform="translate(198 62)" font-family="Inter, 'Segoe UI', Arial, sans-serif">
      <rect width="194" height="44" rx="10" fill="#17163B" stroke="#FB923C" stroke-opacity="0.35"/>
      <text x="14" y="19" fill="#94A3B8" font-size="11" font-weight="600">STREAK WINDOW</text>
      <text x="14" y="36" fill="#F8FAFC" font-size="13" font-weight="700">{escape(m['streak_range'])}</text>

      <rect y="54" width="194" height="44" rx="10" fill="#17163B" stroke="#818CF8" stroke-opacity="0.35"/>
      <text x="14" y="73" fill="#94A3B8" font-size="11" font-weight="600">LONGEST STREAK</text>
      <text x="14" y="90" fill="#FDBA74" font-size="14" font-weight="700">{longest_streak_txt}</text>

      <rect y="108" width="194" height="44" rx="10" fill="#17163B" stroke="#22D3EE" stroke-opacity="0.35"/>
      <text x="14" y="127" fill="#94A3B8" font-size="11" font-weight="600">ACTIVE DAYS (1Y)</text>
      <text x="14" y="144" fill="#22D3EE" font-size="14" font-weight="700">{active_days_txt}</text>
    </g>
  </g>

  <!-- CARD 3: FULL-WIDTH ACTIVITY WAVE & PEAK CADENCE (856 x 140) -->
  <g transform="translate(22 266)" filter="url(#gshShadow)">
    <path d="M16 0 H838 L856 18 V122 L838 140 H16 L0 124 V16 Z" fill="url(#gshCard)" stroke="#818CF8" stroke-opacity="0.55" stroke-width="1.3"/>
    <path d="M0 34 V16 L16 0 H52" fill="none" stroke="#818CF8" stroke-width="2.6" stroke-linecap="round"/>

    <circle cx="24" cy="24" r="4.2" fill="#34D399">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="38" y="28" fill="#A5B4FC" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.4">ACTIVITY CADENCE (14-WEEK PULSE)</text>

    <g transform="translate(22 36)">
      <rect width="500" height="92" rx="12" fill="#0E0F29" stroke="#312E81" stroke-width="1"/>
      <line x1="16" y1="22" x2="484" y2="22" stroke="#1E1B4B" stroke-width="1"/>
      <line x1="16" y1="49" x2="484" y2="49" stroke="#1E1B4B" stroke-width="1"/>
      <line x1="16" y1="76" x2="484" y2="76" stroke="#1E1B4B" stroke-width="1"/>

      <path d="{spark_d}" fill="none" stroke="#22D3EE" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
      <circle r="4.2" fill="#FB923C" filter="url(#gshGlow)">
        <animateMotion dur="4.2s" repeatCount="indefinite" path="{spark_motion}"/>
      </circle>

      {spark_nodes}
      {month_labels}
    </g>

    <g transform="translate(538 36)" font-family="Inter, 'Segoe UI', Arial, sans-serif">
      <rect width="296" height="92" rx="12" fill="#17163B" stroke="#34D399" stroke-opacity="0.45"/>
      <text x="18" y="34" fill="#A7F3D0" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700">PEAK ACTIVITY DAY</text>
      <text x="18" y="64" fill="#F8FAFC" font-size="15" font-weight="700">{m['peak_text']}</text>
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
