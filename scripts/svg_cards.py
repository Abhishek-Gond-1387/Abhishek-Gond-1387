"""Generate Pixel Studio animated SVG cards compatible with GitHub README <img>."""

from __future__ import annotations

import base64
import html
import io
from pathlib import Path
from typing import Sequence

from PIL import Image

from pixel_font import pixel_text_width, svg_pixel_text_path

THEMES = {
    "dark": {
        "bg": "#10151d",
        "border": "#212832",
        "text": "#f0f6fc",
        "subtext": "#8b949e",
        "muted": "#6e7681",
        "accent": "#3fb950",
        "accent_soft": "#238636",
        "icon_bg": "#28303b",
        "icon_fg": "#8b949e",
        "icon_hi": "#c9d1d9",
        "divider": "#2a323d",
        "heatmap": ["#18202a", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "avatar_border": "#e6edf3",
    },
    "light": {
        "bg": "#f6f8fa",
        "border": "#d0d7de",
        "text": "#1f2328",
        "subtext": "#57606a",
        "muted": "#6e7781",
        "accent": "#1a7f37",
        "accent_soft": "#2da44e",
        "icon_bg": "#eaeef2",
        "icon_fg": "#57606a",
        "icon_hi": "#24292f",
        "divider": "#d0d7de",
        "heatmap": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "avatar_border": "#1f2328",
    },
}

LANG_DOT_COLORS = {
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Jupyter Notebook": "#DA5B0B",
    "Markdown": "#083fa1",
    "CSS": "#563d7c",
}

PIXEL_ICONS: dict[str, list[str]] = {
    "abacus": [
        "............",
        ".##########.",
        ".#........#.",
        ".#-oo---o-#.",
        ".#--------#.",
        ".#---o-oo-#.",
        ".#--------#.",
        ".#-o---o--#.",
        ".#........#.",
        ".##########.",
        "..#......#..",
        "............",
    ],
    "safarsetu": [
        "....####....",
        "..########..",
        ".##oo##oo##.",
        ".##oo##oo##.",
        ".##########.",
        ".#oooooooo#.",
        ".##########.",
        ".##......##.",
        "..#..##..#..",
        ".#........#.",
        "#..........#",
        "............",
    ],
    "tbo": [
        "....####....",
        "..##oooo##..",
        ".#oo####oo#.",
        "#o###oo###o#",
        "#o##oooo##o#",
        "#o###oo###o#",
        ".#oo####oo#.",
        "..##oooo##..",
        "....####....",
        ".....##.....",
        "...######...",
        "............",
    ],
    "leetcode": [
        "............",
        "...######...",
        ".###oooo###.",
        ".#.#oooo#.#.",
        ".#.#oooo#.#.",
        "..##oooo##..",
        "....####....",
        ".....##.....",
        ".....##.....",
        "...######...",
        "..########..",
        "............",
    ],
    "dsv": [
        "....####....",
        ".....##.....",
        ".....##.....",
        "....#..#....",
        "...#....#...",
        "..#..oo..#..",
        ".#..oooo..#.",
        ".#.oooooo.#.",
        ".#oooooooo#.",
        "..########..",
        "............",
        "............",
    ],
    "mascot": [
        "..#......#..",
        "...#....#...",
        "..########..",
        ".##o####o##.",
        "############",
        "#o########o#",
        "#.#......#.#",
        "...##..##...",
        "............",
        ".#........#.",
        "............",
        "............",
    ],
}

FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO_STACK = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def _pixelated_avatar_data_uri(avatar_path: Path, grid_px: int = 36) -> str:
    """Downscale avatar to a crisp pixel-art PNG and return base64 data URI."""
    img = Image.open(avatar_path).convert("RGB")
    small = img.resize((grid_px, grid_px), Image.Resampling.BILINEAR)
    up = small.resize((108, 108), Image.Resampling.NEAREST)
    buf = io.BytesIO()
    up.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _wrap_text(text: str, max_chars: int = 38, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and sum(len(x) for x in lines) < len(text) - max_lines:
        if len(lines[-1]) > max_chars - 3:
            lines[-1] = lines[-1][: max_chars - 3].rstrip() + "..."
    return lines


def render_about_svg(
    out_path: Path,
    theme_name: str,
    name: str,
    bio: str,
    location: str,
    followers: int,
    repos: int,
    stars: int,
    avatar_path: Path,
) -> Path:
    t = THEMES[theme_name]
    heading_d = svg_pixel_text_path("> ABOUT", x=32, y=28, px=2.2, spacing=1)
    cursor_x = 32 + pixel_text_width("> ABOUT", px=2.2, spacing=1) + 6
    avatar_uri = _pixelated_avatar_data_uri(avatar_path)
    meta = f"{location}  \u00b7  {followers} followers  \u00b7  {repos} repositories  \u00b7  \u2605 {stars} stars"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="166" viewBox="0 0 840 166" role="img" aria-label="About {html.escape(name)}">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    .cursor {{ animation: blink 1.1s steps(1, end) infinite; }}
  </style>
  <rect x="0.5" y="0.5" width="839" height="165" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
  <path d="{heading_d}" fill="{t['accent']}" shape-rendering="crispEdges"/>
  <rect class="cursor" x="{cursor_x:g}" y="28" width="6" height="15.4" fill="{t['accent']}" shape-rendering="crispEdges"/>
  <text x="32" y="78" fill="{t['text']}" font-family="{FONT_STACK}" font-size="21" font-weight="800" letter-spacing="0.3">{html.escape(name.upper())}</text>
  <text x="32" y="102" fill="{t['subtext']}" font-family="{FONT_STACK}" font-size="13.5">{html.escape(bio)}</text>
  <text x="32" y="138" fill="{t['muted']}" font-family="{MONO_STACK}" font-size="11.5">{html.escape(meta)}</text>
  <g transform="translate(698, 29)">
    <rect x="-2" y="-2" width="112" height="112" fill="none" stroke="{t['avatar_border']}" stroke-width="2"/>
    <image href="{avatar_uri}" width="108" height="108" style="image-rendering: pixelated;"/>
  </g>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path


def _counting_steps(target_int: int, suffix: str = "") -> list[str]:
    if target_int <= 0:
        return [f"0{suffix}"]
    steps = []
    for frac in (0.0, 0.18, 0.38, 0.58, 0.78, 0.92, 1.0):
        val = int(round(target_int * frac))
        label = f"{val}{suffix}"
        if not steps or steps[-1] != label:
            steps.append(label)
    if steps[-1] != f"{target_int}{suffix}":
        steps[-1] = f"{target_int}{suffix}"
    return steps


def render_stats_svg(
    out_path: Path,
    theme_name: str,
    commits: int,
    pull_reqs: int,
    stars: int,
    best_streak: int,
) -> Path:
    t = THEMES[theme_name]
    cols = [
        (36, commits, "", "COMMITS", 0.0),
        (240, pull_reqs, "", "PULL REQS", 0.12),
        (444, stars, "", "STARS", 0.24),
        (648, best_streak, "D", "BEST STREAK", 0.36),
    ]

    keyframes_css = []
    groups = []
    for c_idx, (cx, val, suffix, label, delay) in enumerate(cols):
        seq = _counting_steps(val, suffix)
        n = len(seq)
        if n == 1:
            d = svg_pixel_text_path(seq[0], x=cx, y=22, px=3.6, spacing=1)
            groups.append(f'  <path d="{d}" fill="{t["text"]}" shape-rendering="crispEdges"/>')
        else:
            step_dur = 1.0 / n
            for s_idx, txt in enumerate(seq):
                d = svg_pixel_text_path(txt, x=cx, y=22, px=3.6, spacing=1)
                cls = f"c{c_idx}s{s_idx}"
                if s_idx < n - 1:
                    start_p = s_idx * step_dur * 100
                    end_p = (s_idx + 1) * step_dur * 100
                    keyframes_css.append(
                        f"@keyframes k{cls}{{0%,{max(0, start_p - 0.1):.1f}%{{opacity:0}}"
                        f"{start_p:.1f}%,{end_p - 0.1:.1f}%{{opacity:1}}"
                        f"{end_p:.1f}%,100%{{opacity:0}}}}"
                        f".{cls}{{opacity:0;animation:k{cls} 1.05s linear {delay:.2f}s forwards}}"
                    )
                    groups.append(f'  <path class="{cls}" d="{d}" fill="{t["accent"]}" shape-rendering="crispEdges"/>')
                else:
                    start_p = s_idx * step_dur * 100
                    keyframes_css.append(
                        f"@keyframes k{cls}{{0%,{max(0, start_p - 0.1):.1f}%{{opacity:0}}"
                        f"{start_p:.1f}%,100%{{opacity:1}}}}"
                        f".{cls}{{opacity:0;animation:k{cls} 1.05s linear {delay:.2f}s forwards}}"
                    )
                    groups.append(f'  <path class="{cls}" d="{d}" fill="{t["text"]}" shape-rendering="crispEdges"/>')

        groups.append(
            f'  <text x="{cx}" y="70" fill="{t["muted"]}" font-family="{MONO_STACK}" '
            f'font-size="11.5" letter-spacing="1.1">{html.escape(label)}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="94" viewBox="0 0 840 94" role="img" aria-label="GitHub Statistics">
  <style>
    {"".join(keyframes_css)}
  </style>
  <rect x="0.5" y="0.5" width="839" height="93" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
{chr(10).join(groups)}
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path


def render_projects_divider_svg(out_path: Path, theme_name: str) -> Path:
    t = THEMES[theme_name]
    heading_d = svg_pixel_text_path("> PROJECTS", x=2, y=7, px=2.4, spacing=1)
    line_x = 2 + pixel_text_width("> PROJECTS", px=2.4, spacing=1) + 18
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="30" viewBox="0 0 840 30" role="img" aria-label="Projects section">
  <path d="{heading_d}" fill="{t['accent']}" shape-rendering="crispEdges"/>
  <line x1="{line_x:g}" y1="15" x2="838" y2="15" stroke="{t['divider']}" stroke-width="1.5" stroke-dasharray="2 6"/>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path


def _icon_svg_paths(icon_key: str, ox: int, oy: int, cell: int = 4) -> tuple[str, str]:
    grid = PIXEL_ICONS.get(icon_key, PIXEL_ICONS["mascot"])
    main_parts = []
    hi_parts = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "#":
                main_parts.append(f"M{ox + c * cell},{oy + r * cell}h{cell}v{cell}h-{cell}z")
            elif ch == "o":
                hi_parts.append(f"M{ox + c * cell},{oy + r * cell}h{cell}v{cell}h-{cell}z")
    return "".join(main_parts), "".join(hi_parts)


def render_repo_card_svg(
    out_path: Path,
    theme_name: str,
    name: str,
    description: str,
    language: str,
    stars: int,
    icon_key: str,
) -> Path:
    t = THEMES[theme_name]
    main_d, hi_d = _icon_svg_paths(icon_key, ox=34, oy=42, cell=4)
    lines = _wrap_text(description, max_chars=44, max_lines=2)
    desc_svg = "\n".join(
        f'  <text x="112" y="{54 + idx * 16}" fill="{t["subtext"]}" font-family="{FONT_STACK}" font-size="11.5">{html.escape(line)}</text>'
        for idx, line in enumerate(lines)
    )
    title_size = "13" if len(name) > 22 else "14"
    dot_col = LANG_DOT_COLORS.get(language, t["subtext"])
    star_d = (
        "M120,104h2v2h-2z M116,106h10v2h-10z M118,108h6v2h-6z "
        "M117,110h3v2h-3z M122,110h3v2h-3z"
    )
    lang_x = 112 + 12
    star_offset = lang_x + len(language) * 6.8 + 16

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="412" height="132" viewBox="0 0 412 132" role="img" aria-label="{html.escape(name)} repository">
  <style>
    @keyframes pulse {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
    .glow {{ animation: pulse 2.8s ease-in-out infinite; }}
  </style>
  <rect x="0.5" y="0.5" width="411" height="131" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
  <rect x="20" y="28" width="76" height="76" rx="8" fill="{t['icon_bg']}"/>
  <path d="{main_d}" fill="{t['icon_fg']}" shape-rendering="crispEdges"/>
  <path class="glow" d="{hi_d}" fill="{t['icon_hi']}" shape-rendering="crispEdges"/>
  <text x="112" y="34" fill="{t['text']}" font-family="{FONT_STACK}" font-size="{title_size}" font-weight="700">{html.escape(name)}</text>
{desc_svg}
  <circle cx="116" cy="109" r="4" fill="{dot_col}"/>
  <text x="{lang_x}" y="113" fill="{t['subtext']}" font-family="{MONO_STACK}" font-size="11.5">{html.escape(language)}</text>
  <g transform="translate({star_offset - 116:.1f}, 0)">
    <path d="{star_d}" fill="{t['accent']}" shape-rendering="crispEdges"/>
    <text x="132" y="113" fill="{t['accent']}" font-family="{MONO_STACK}" font-size="11.5" font-weight="600">{stars}</text>
  </g>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path


def render_activity_svg(
    out_path: Path,
    theme_name: str,
    weeks: Sequence[Sequence[int]],
    current_streak: int,
    best_streak: int,
    this_year: int,
) -> Path:
    t = THEMES[theme_name]
    heading_d = svg_pixel_text_path("> ACTIVITY", x=32, y=28, px=2.2, spacing=1)
    cursor_x = 32 + pixel_text_width("> ACTIVITY", px=2.2, spacing=1) + 6

    # Render last 26 weeks (columns) x 7 days (rows)
    cols = list(weeks[-26:])
    while len(cols) < 26:
        cols.insert(0, [0] * 7)

    cells_svg = []
    ox, oy = 32, 62
    size, gap = 13, 2
    step = size + gap
    for c_idx, col in enumerate(cols):
        delay = c_idx * 0.03
        col_rects = []
        for r_idx in range(7):
            lvl = col[r_idx] if r_idx < len(col) else 0
            lvl = max(0, min(4, lvl))
            fill = t["heatmap"][lvl]
            rx = ox + c_idx * step
            ry = oy + r_idx * step
            col_rects.append(
                f'<rect class="cell" x="{rx}" y="{ry}" width="{size}" height="{size}" rx="2" fill="{fill}"/>'
            )
        cells_svg.append(
            f'  <g style="opacity:0;animation:popIn 0.45s ease-out {delay:.2f}s forwards">{"".join(col_rects)}</g>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="202" viewBox="0 0 840 202" role="img" aria-label="GitHub Activity">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes popIn {{ from {{ opacity: 0; transform: translateY(3px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    .cursor {{ animation: blink 1.1s steps(1, end) infinite; }}
    .cell {{ transition: filter 0.18s ease, stroke 0.18s ease; }}
    .cell:hover {{ filter: brightness(1.25); stroke: {t['accent']}; stroke-width: 1; }}
  </style>
  <rect x="0.5" y="0.5" width="839" height="201" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
  <path d="{heading_d}" fill="{t['accent']}" shape-rendering="crispEdges"/>
  <rect class="cursor" x="{cursor_x:g}" y="28" width="6" height="15.4" fill="{t['accent']}" shape-rendering="crispEdges"/>
{chr(10).join(cells_svg)}
  <g transform="translate(492, 62)">
    <text x="0" y="10" fill="{t['muted']}" font-family="{MONO_STACK}" font-size="10" letter-spacing="1">CURRENT STREAK</text>
    <text x="0" y="30" fill="{t['text']}" font-family="{FONT_STACK}" font-size="16" font-weight="800">{current_streak} days</text>
    <text x="0" y="60" fill="{t['muted']}" font-family="{MONO_STACK}" font-size="10" letter-spacing="1">BEST STREAK</text>
    <text x="0" y="80" fill="{t['text']}" font-family="{FONT_STACK}" font-size="16" font-weight="800">{best_streak} days</text>
    <text x="0" y="110" fill="{t['muted']}" font-family="{MONO_STACK}" font-size="10" letter-spacing="1">THIS YEAR</text>
    <text x="0" y="130" fill="{t['text']}" font-family="{FONT_STACK}" font-size="16" font-weight="800">{this_year}</text>
  </g>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path
