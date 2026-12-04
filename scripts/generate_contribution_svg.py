"""Generate a custom GitHub contribution heatmap SVG from live GraphQL data.

Authenticates using PROFILE_READ_TOKEN (never the default GITHUB_TOKEN) so the
contribution calendar reflects the profile owner's GitHub activity. Never writes
fabricated values or overwrites an existing SVG if the API call fails.
"""

from __future__ import annotations

import argparse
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

CONTRIBUTION_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

LEVEL_STYLE = {
    "NONE": ("#151438", "#2B2866", 0.92),
    "FIRST_QUARTILE": ("#2C2972", "#4338CA", 1.0),
    "SECOND_QUARTILE": ("#4F46E5", "#6366F1", 1.0),
    "THIRD_QUARTILE": ("#06B6D4", "#22D3EE", 1.0),
    "FOURTH_QUARTILE": ("#FB923C", "#FDBA74", 1.0),
}

MONTH_NAMES = [
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]


def fetch_contribution_calendar(login: str, token: str) -> dict:
    """Fetch the live contributionCalendar object for ``login`` via GraphQL."""
    payload = json.dumps(
        {"query": CONTRIBUTION_QUERY, "variables": {"login": login}}
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"{login}-profile-contribution-svg",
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

    return calendar


def _format_date_range(weeks: list[dict]) -> str:
    dates = [
        day["date"]
        for week in weeks
        for day in week.get("contributionDays", [])
        if day.get("date")
    ]
    if not dates:
        return ""
    start = datetime.strptime(dates[0], "%Y-%m-%d").strftime("%b %d, %Y")
    end = datetime.strptime(dates[-1], "%Y-%m-%d").strftime("%b %d, %Y")
    return f"{start} — {end}"


def render_contribution_svg(calendar: dict, login: str) -> str:
    """Render a self-contained, GitHub-compatible SVG from GraphQL calendar data."""
    weeks = calendar["weeks"]
    total = int(calendar["totalContributions"])
    date_range = _format_date_range(weeks)

    num_weeks = len(weeks)
    cell = 11.5
    gap = 3.5
    step = cell + gap
    grid_x = 58.0
    grid_y = 92.0
    grid_w = num_weeks * step - gap
    width = max(860, int(round(grid_x + grid_w + 34)))
    height = 258

    cells_svg: list[str] = []
    month_labels: list[str] = []
    seen_months: set[tuple[int, int]] = set()
    last_label_x = -999.0

    for w_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        x = grid_x + w_idx * step

        for day in days:
            d_str = day["date"]
            dt = datetime.strptime(d_str, "%Y-%m-%d")
            # GitHub weeks run Sunday (weekday 6 -> row 0) to Saturday (weekday 5 -> row 6)
            row = (dt.weekday() + 1) % 7
            y = grid_y + row * step

            if row == 0 or (w_idx == 0 and day is days[0]):
                ym = (dt.year, dt.month)
                if ym not in seen_months and (x - last_label_x) >= 34:
                    seen_months.add(ym)
                    month_labels.append(
                        f'<text x="{x:.1f}" y="{grid_y - 12:.1f}" fill="#94B5D8" '
                        f'font-size="10.5" font-weight="500">{MONTH_NAMES[dt.month]}</text>'
                    )
                    last_label_x = x

            count = int(day["contributionCount"])
            level = day.get("contributionLevel", "NONE")
            fill, stroke, opacity = LEVEL_STYLE.get(level, LEVEL_STYLE["NONE"])
            noun = "contribution" if count == 1 else "contributions"
            title_text = escape(f"{d_str}: {count} {noun}")

            cells_svg.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'rx="2.6" fill="{fill}" stroke="{stroke}" stroke-width="0.7" '
                f'opacity="{opacity}">'
                f"<title>{title_text}</title></rect>"
            )
            if level == "FOURTH_QUARTILE":
                cx = x + cell / 2
                cy = y + cell / 2
                cells_svg.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.4" fill="#FFFBEB" opacity="0.95"/>'
                )

    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_labels_svg = [
        f'<text x="{grid_x - 10:.1f}" y="{grid_y + row * step + 9.5:.1f}" '
        f'text-anchor="end" fill="#8EAED2" font-size="10">{label}</text>'
        for row, label in day_labels
    ]

    legend_levels = [
        "NONE",
        "FIRST_QUARTILE",
        "SECOND_QUARTILE",
        "THIRD_QUARTILE",
        "FOURTH_QUARTILE",
    ]
    legend_x = width - 178
    legend_y = height - 29
    legend_swatches = []
    for idx, lvl in enumerate(legend_levels):
        sx = legend_x + 34 + idx * 16
        fill, stroke, _ = LEVEL_STYLE[lvl]
        legend_swatches.append(
            f'<rect x="{sx}" y="{legend_y - 9.5}" width="11" height="11" rx="2.4" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="0.7"/>'
        )
        if lvl == "FOURTH_QUARTILE":
            legend_swatches.append(
                f'<circle cx="{sx + 5.5}" cy="{legend_y - 4}" r="1.3" fill="#FFFBEB"/>'
            )

    safe_login = escape(login)
    safe_range = escape(date_range)
    contrib_noun = "contribution" if total == 1 else "contributions"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="ca-title ca-desc">
  <title id="ca-title">GitHub Contribution Activity — {safe_login}</title>
  <desc id="ca-desc">Verified GitHub contribution calendar for {safe_login}: {total:,} {contrib_noun} across {safe_range}.</desc>
  <defs>
    <linearGradient id="caBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0E0F29"/>
      <stop offset="0.52" stop-color="#191746"/>
      <stop offset="1" stop-color="#282468"/>
    </linearGradient>
    <linearGradient id="caBorder" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#22D3EE" stop-opacity="0.6"/>
      <stop offset="0.5" stop-color="#818CF8" stop-opacity="0.6"/>
      <stop offset="1" stop-color="#FB923C" stop-opacity="0.55"/>
    </linearGradient>
    <radialGradient id="caAura" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#6366F1" stop-opacity="0.22"/>
      <stop offset="1" stop-color="#191746" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20" fill="url(#caBg)" stroke="url(#caBorder)" stroke-width="1.5"/>
  <ellipse cx="{width * 0.55:.1f}" cy="{height * 0.52:.1f}" rx="{width * 0.36:.1f}" ry="95" fill="url(#caAura)"/>

  <g font-family="Inter, 'Segoe UI', Arial, sans-serif">
    <circle cx="34" cy="30" r="4.2" fill="#22D3EE">
      <animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/>
    </circle>
    <text x="46" y="34" fill="#22D3EE" font-size="11" font-weight="700" letter-spacing="2">CONTRIBUTION TELEMETRY</text>
    <text x="30" y="54" fill="#F8FAFC" font-size="14" font-weight="600">{total:,} {contrib_noun}</text>
    <text x="{width - 30}" y="34" text-anchor="end" fill="#A5B4FC" font-size="11.5" font-weight="600">@{safe_login}</text>
    <text x="{width - 30}" y="52" text-anchor="end" fill="#94A3B8" font-size="11">{safe_range}</text>
    <line x1="30" y1="64" x2="{width - 30}" y2="64" stroke="#818CF8" stroke-opacity="0.28" stroke-width="1"/>

    {''.join(month_labels)}
    {''.join(day_labels_svg)}
    {''.join(cells_svg)}

    <!-- Animated HUD Contribution Scanner / Snake Path across grid -->
    <rect x="{grid_x:.1f}" y="{grid_y:.1f}" width="12" height="{7 * step - gap:.1f}" rx="4" fill="#22D3EE" opacity="0.16">
      <animate attributeName="x" values="{grid_x:.1f};{grid_x + grid_w - 12:.1f};{grid_x:.1f}" dur="9s" repeatCount="indefinite"/>
    </rect>
    <circle r="3.6" fill="#FB923C" opacity="0.92">
      <animateMotion dur="9s" repeatCount="indefinite" path="M{grid_x + 6:.1f},{grid_y + 6:.1f} H{grid_x + grid_w - 6:.1f} V{grid_y + 3 * step + 6:.1f} H{grid_x + 6:.1f} V{grid_y + 6 * step + 6:.1f} H{grid_x + grid_w - 6:.1f}"/>
    </circle>

    <line x1="30" y1="{height - 46}" x2="{width - 30}" y2="{height - 46}" stroke="#A8C7E8" stroke-opacity="0.12" stroke-width="1"/>
    <text x="30" y="{legend_y}" fill="#8EAED2" font-size="10.5">Live data via GitHub GraphQL API</text>
    <text x="{legend_x}" y="{legend_y}" fill="#94B5D8" font-size="10.5">Less</text>
    {''.join(legend_swatches)}
    <text x="{legend_x + 120}" y="{legend_y}" fill="#94B5D8" font-size="10.5">More</text>
  </g>
</svg>
"""
    # Validate well-formed XML before returning
    ET.fromstring(svg)
    return svg


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".tmp-contrib-", suffix=".svg", dir=str(path.parent)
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
        help="GitHub username whose contribution calendar to query.",
    )
    parser.add_argument(
        "--output",
        default="assets/illustrations/contribution-art.svg",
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
            "PROFILE_READ_TOKEN is not configured. Skipping SVG generation so no "
            "fabricated or unauthenticated data is written."
        )
        if args.skip_if_missing:
            print(f"::notice::{msg}")
            return 0
        print(f"Error: {msg}", file=sys.stderr)
        return 1

    try:
        calendar = fetch_contribution_calendar(args.login, token)
        svg = render_contribution_svg(calendar, args.login)
    except Exception as exc:
        print(
            f"Error generating contribution SVG (existing file preserved): {exc}",
            file=sys.stderr,
        )
        return 1

    output_path = Path(args.output)
    if output_path.exists() and output_path.read_text(encoding="utf-8") == svg:
        print("Contribution SVG is already up to date.")
        return 0

    atomic_write(output_path, svg)
    print(f"Updated {output_path} for @{args.login}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
