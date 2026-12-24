"""Pure SVG renderer for the portfolio 3D telemetry dashboard."""
from __future__ import annotations

from datetime import date
from math import sqrt
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.telemetry_metrics import TelemetryData, compute_telemetry_hash

HASH_PATTERN = re.compile(r"<!--\s*telemetry-hash:\s*([0-9a-fA-F]{64})\s*-->")


def extract_existing_hash(svg_text: str) -> str | None:
    """Return the embedded SHA-256 telemetry hash from an SVG string, if present."""
    match = HASH_PATTERN.search(svg_text)
    return match.group(1).lower() if match else None


def _plural(count: int, singular: str, plural: str) -> str:
    return f"{count:,} {singular if count == 1 else plural}"


def _resolve_grid_cells(days_52w: list[dict]) -> list[tuple[int, int, int]]:
    """Return sorted (week_idx, day_idx, count) tuples ordered back-to-front."""
    cells: list[tuple[int, int, int]] = []
    inferred_week = 0
    prev_weekday: int | None = None
    for d in days_52w:
        count = int(d.get("contributionCount", 0))
        weekday = int(d.get("weekday", 0))
        if "week_idx" in d:
            week_idx = int(d["week_idx"])
        else:
            if prev_weekday is not None and weekday <= prev_weekday:
                inferred_week += 1
            week_idx = inferred_week
            prev_weekday = weekday
        cells.append((week_idx, weekday, count))
    cells.sort(key=lambda c: (c[0], c[1]))
    return cells


def _terrain(days: list[dict]) -> str:
    cells = _resolve_grid_cells(days)
    peak = max((count for _, _, count in cells), default=0)
    result = []
    for week, day, count in cells:
        # A square-root scale keeps quiet days visible beside large bursts.
        level = sqrt(count / peak) if peak else 0
        h = round(5 + 125 * level)
        x, y = 144 + 19 * week - 15 * day, 230 + 2 * week + 10 * day
        top, left, right = ("#34392a", "#24281c", "#1c2016")
        if count:
            top = f"rgb({round(120+108*level)},{round(175+80*level)},25)"
            left, right = "#799a0c", "#4a6208"
        result.append(f"""<g class="day" transform="translate({x} {y-h})" stroke="#11120e" stroke-width=".8">
<path fill="{left}" d="M-14 9l18 2v{h}l-18 -2Z"/>
<path fill="{right}" d="M4 11l14 -9v{h}l-14 9Z"/>
<path fill="{top}" style="animation-delay:{week*.085-7:.2f}s" d="M0 0l18 2 -14 9 -18 -2Z"/>
</g>""")
    return "\n".join(result)


def _text(x, y, value, size=24, color="#f2f2ec", anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')


def render_telemetry_svg(data: TelemetryData, synced_label_wib: str) -> str:
    lime, muted = "#d2ff00", "#c3c8b6"
    days = data.days_52w
    streak = data.streak
    peak = max(days, key=lambda d: d["contributionCount"], default=None)
    period = ""
    if days:
        start, end = (date.fromisoformat(d["date"]) for d in (days[0], days[-1]))
        period = f"{start:%d %b %Y} – {end:%d %b %Y}"
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="880" viewBox="0 0 1200 880" preserveAspectRatio="none" font-family="Arial, sans-serif">
<!-- telemetry-hash: {compute_telemetry_hash(data)} -->
<title>GitHub activity · {data.total_contributions_52w:,} contributions · {period}</title>
<style>
@media (prefers-reduced-motion:no-preference) {{
.day path:last-child {{ animation: shine 7s linear infinite }}
@keyframes shine {{ 0%,94%,100% {{filter:brightness(1)}} 97% {{filter:brightness(1.65)}} }}
}}
</style>
<defs>
  <linearGradient id="sky" x2="0" y2="1">
    <stop stop-color="#151f17"/><stop offset=".3" stop-color="#2b371e"/>
    <stop offset=".5" stop-color="#151f17"/><stop offset="1" stop-color="#111912"/>
  </linearGradient>
  <pattern id="stars" width="167" height="91" patternUnits="userSpaceOnUse">
    <path stroke="#edffc2" stroke-width="2" d="M9 13h2M39 72h3M114 27h2M160 85h2"/>
  </pattern>
</defs>
<rect width="1200" height="880" fill="url(#sky)"/>
<rect y="12" width="1200" height="308" fill="url(#stars)" opacity=".27"/>
<path fill="#11160f" opacity=".5" d="M0 237h28v-10h43v-19h37v-12h34v16h28v10h37v7h58v-13h32v-11h33v-9h50v-15h39v14h23v13h32v12h57v16h31v20h37v-15h61v-12h30v-13h38v-12h39v-8h21v14h47v17h50v18h46v12h41v-15h26v-12h33v-14h43v-14h37v-22h47v-14h44v-11h40H1200V414H0Z"/>
<path stroke="#444937" d="M42 421H1158M42 563H1158"/>""",
        _text(42, 65, f"{data.total_contributions_52w:,} contributions", 48, lime, weight=700),
        _text(1158, 57, period, 25, muted, "end"),
        _terrain(days),
        _text(42, 385, f"{streak.active_days_52w} ACTIVE DAYS", 22, muted),
    ]
    if peak and peak["contributionCount"]:
        parts.append(_text(1158, 120, f'Peak  {peak["contributionCount"]:,}  /  {peak["date"]}', 23, lime, "end"))
    stats = [
        (42, f"{data.total_contributions_all_time:,} Total", "All-time contributions"),
        (348, _plural(streak.current_days, "Day", "Days"), "Current streak"),
        (608, _plural(streak.longest_days, "Day", "Days"), "Longest streak"),
        (864, _plural(data.total_repos, "Repository", "Repositories"),
         f"{data.public_repos} public · {data.private_repos} private"),
    ]
    for x, number, label in stats:
        parts.extend([_text(x, 486, number, 36, weight=700), _text(x, 529, label, 24, muted)])

    parts.append(_text(42, 616, "Language groups", 33, lime, weight=700))
    parts.append(_text(1158, 613, "Equal weight per repository", 23, muted, "end"))
    if not data.languages:
        parts.append(_text(42, 706, "No language data available"))
    for i, lang in enumerate(data.languages):
        x, y = 42 + (i % 2)*586, 670 + (i//2)*65
        parts.extend([
            _text(x, y, lang.name, 25),
            _text(x+530, y, f"{lang.percentage}%", 25, lime, "end"),
            f'<rect x="{x}" y="{y+11}" width="530" height="8" fill="#373c2c"/>',
            f'<rect x="{x}" y="{y+11}" width="{5.3*lang.percentage:.1f}" height="8" fill="{lime}"/>',
        ])
    parts.append(_text(1158, 861, f"UPDATED {synced_label_wib}", 21, muted, "end"))
    return "\n".join(parts) + "\n</svg>\n"
